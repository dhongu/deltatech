import ast
import logging
import os
import re
import shutil
import tempfile
from urllib.parse import quote, urlsplit, urlunsplit

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

try:
    import git  # GitPython
except Exception:  # pragma: no cover
    git = None

_logger = logging.getLogger(__name__)

# a module name is a single directory name inside the cloned repository
MODULE_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


class TransportRepo(models.Model):
    _name = "transport.repo"
    _description = "Transport Repository Configuration"

    name = fields.Char(required=True, string="Repository Name")
    module_name = fields.Char(required=True, string="Module Code", help="Folded module name from repository")
    repo_url = fields.Char(required=True, string="Git URL")
    repo_branch = fields.Char(required=True, string="Branch")
    credential_type = fields.Selection([("ssh", "SSH Key"), ("https", "HTTPS")], default="https")
    ssh_key = fields.Binary(string="SSH Private Key", groups="base.group_system")
    username = fields.Char(string="Git Username", groups="base.group_system")
    password = fields.Char(string="Git Token / Password", groups="base.group_system")
    repo_local_path = fields.Char(string="Local Path")

    @api.constrains("module_name")
    def _check_module_name(self):
        for repo in self:
            if not MODULE_NAME_RE.match(repo.module_name or ""):
                raise ValidationError(
                    self.env._(
                        "The module code may contain only letters, digits and underscores (got: %s).",
                        repo.module_name,
                    )
                )

    def _check_transport_access(self):
        """Git credentials and repository writes are reserved to Settings administrators."""
        if not self.env.is_system():
            raise AccessError(self.env._("Only administrators can run transport repository operations."))

    # ========= Repo operations (moved from transport_utils) =========
    def _non_interactive_env(self):
        return {"GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "true"}

    def _credentialized_url(self, base_url: str):
        split = urlsplit(base_url)
        if split.scheme not in ("http", "https"):
            raise UserError("Remote URL must be HTTPS to use token authentication.")
        safe_user = quote((self.username or ""), safe="")
        safe_pass = quote((self.password or ""), safe="")
        netloc = split.hostname or ""
        if split.port:
            netloc = f"{netloc}:{split.port}"
        auth_netloc = f"{safe_user}:{safe_pass}@{netloc}"
        return urlunsplit((split.scheme, auth_netloc, split.path, split.query, split.fragment))

    def _clone_to_temp(self):
        self.ensure_one()
        self._check_transport_access()
        if git is None:
            raise UserError("GitPython (package 'GitPython') is not installed.")
        if self.credential_type != "https" or not self.username or not self.password:
            raise UserError("Repository must be configured for HTTPS with username and token (password).")
        tmp_dir = tempfile.mkdtemp(prefix="odoo_transport_clone_")
        repo_obj = None
        try:
            cred_url = self._credentialized_url(self.repo_url)
            _logger.info("[Transport] Cloning %s branch %s into %s", self.repo_url, self.repo_branch, tmp_dir)
            with git.Git().custom_environment(**self._non_interactive_env()):
                try:
                    repo_obj = git.Repo.clone_from(cred_url, tmp_dir, branch=self.repo_branch, single_branch=True)
                except Exception:
                    repo_obj = git.Repo.clone_from(cred_url, tmp_dir)
            # restore origin url without credentials
            with repo_obj.git.custom_environment(**self._non_interactive_env()):
                origin = repo_obj.remote("origin")
                origin.set_url(self.repo_url)
            # checkout/create branch
            with repo_obj.git.custom_environment(**self._non_interactive_env()):
                if self.repo_branch in [h.name for h in repo_obj.heads]:
                    repo_obj.git.checkout(self.repo_branch)
                else:
                    remote_ref = None
                    try:
                        for r in repo_obj.remotes.origin.refs:
                            if r.name.endswith(f"/{self.repo_branch}"):
                                remote_ref = r
                                break
                    except Exception:
                        remote_ref = None
                    if remote_ref is not None:
                        new_head = repo_obj.create_head(self.repo_branch, remote_ref)
                        new_head.set_tracking_branch(remote_ref)
                        new_head.checkout()
                    else:
                        new_head = repo_obj.create_head(self.repo_branch)
                        new_head.checkout()
            return tmp_dir, repo_obj
        except Exception:
            if repo_obj is not None:
                repo_obj.close()
            shutil.rmtree(tmp_dir, ignore_errors=True)
            raise

    def _write_csv_and_update_manifest(self, repo_root: str, filename: str, data_content: str):
        """Write CSV under cloned repo and ensure manifest references it. Returns
        (csv_abs_path, manifest_abs_path, manifest_changed: bool, rel_manifest_path)
        """
        self.ensure_one()
        self._check_transport_access()
        sanitized = filename.strip().lstrip("/").replace("\\", "/")
        parts = [p for p in sanitized.split("/") if p not in ("", ".", "..")]
        if not parts:
            raise UserError(self.env._("Invalid export filename."))
        if not MODULE_NAME_RE.match(self.module_name or ""):
            raise UserError(self.env._("Invalid module code: %s", self.module_name))
        rel_manifest_path = os.path.join("data", *parts)
        root_real = os.path.realpath(repo_root)
        module_root = os.path.join(repo_root, self.module_name)
        csv_abs_path = os.path.join(module_root, rel_manifest_path)
        # resolve symlinks: the module and the target file must stay inside the clone
        for path in (module_root, csv_abs_path):
            if os.path.commonpath([root_real, os.path.realpath(path)]) != root_real:
                raise UserError(self.env._("The export path is outside the repository clone."))
        # validate the target module before any write on disk
        if not os.path.isfile(os.path.join(module_root, "__manifest__.py")):
            raise UserError(self.env._("__manifest__.py was not found in %s.", module_root))
        os.makedirs(os.path.dirname(csv_abs_path), exist_ok=True)
        if os.path.commonpath([root_real, os.path.realpath(csv_abs_path)]) != root_real:
            raise UserError(self.env._("The export path is outside the repository clone."))
        with open(csv_abs_path, "w", encoding="utf-8", newline="") as f:
            f.write(data_content)
        manifest_abs_path, changed = self._ensure_manifest_has_data_at(module_root, rel_manifest_path)
        return csv_abs_path, manifest_abs_path, changed, rel_manifest_path

    def _ensure_manifest_has_data_at(self, module_root_path: str, rel_manifest_path: str):
        manifest_path = os.path.join(module_root_path, "__manifest__.py")
        if not os.path.exists(manifest_path):
            raise UserError(f"__manifest__.py was not found in {module_root_path}.")
        with open(manifest_path, encoding="utf-8") as f:
            content = f.read()
        tree = ast.parse(content)
        dict_node = None
        if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Dict):
            dict_node = tree.body[0].value
        elif tree.body and isinstance(tree.body[0], ast.Assign) and isinstance(tree.body[0].value, ast.Dict):
            dict_node = tree.body[0].value
        if dict_node is None:
            raise UserError("The structure of __manifest__.py could not be parsed as a dict.")
        manifest_dict = ast.literal_eval(dict_node)
        data_list = manifest_dict.get("data") or []
        if rel_manifest_path not in data_list:
            data_list.append(rel_manifest_path)
            manifest_dict["data"] = data_list
            import pprint

            rendered = pprint.pformat(manifest_dict, width=120, sort_dicts=False) + "\n"
            with open(manifest_path, "w", encoding="utf-8") as f:
                f.write(rendered)
            return manifest_path, True
        return manifest_path, False

    def _commit_and_push(self, repo_obj, commit_message: str):
        self.ensure_one()
        self._check_transport_access()
        with repo_obj.git.custom_environment(**self._non_interactive_env()):
            repo_obj.git.add(A=True)
            if repo_obj.is_dirty(index=True, working_tree=True, untracked_files=True):
                repo_obj.index.commit(commit_message)
                try:
                    origin = repo_obj.remote("origin")
                except Exception as e:
                    raise UserError("No 'origin' remote configured in cloned repo.") from e
                # determine if tracking exists
                try:
                    tracking = repo_obj.head.reference.tracking_branch()
                except Exception:
                    tracking = None
                # temporarily set credentialized url and push
                cred_url = self._credentialized_url(list(origin.urls)[0])
                try:
                    origin.set_url(cred_url)
                    if tracking is None:
                        repo_obj.git.push("--set-upstream", "origin", self.repo_branch)
                    else:
                        push_infos = origin.push(refspec=f"HEAD:{self.repo_branch}")
                        self._check_push_result(push_infos)
                finally:
                    origin.set_url(self.repo_url)
            else:
                _logger.info("[Transport] No changes to commit in temp repo %s", repo_obj.working_tree_dir)

    def _check_push_result(self, push_infos):
        """GitPython does not raise on a rejected push: it reports it in the result flags."""
        failed = git.PushInfo.ERROR | git.PushInfo.REJECTED | git.PushInfo.REMOTE_REJECTED | git.PushInfo.REMOTE_FAILURE
        details = "; ".join(info.summary.strip() for info in push_infos if info.flags & failed)
        if not details and push_infos.error:
            details = str(push_infos.error)
        if details or not push_infos:
            raise UserError(
                self.env._(
                    "Push to branch %(branch)s was rejected: %(details)s",
                    branch=self.repo_branch,
                    details=details,
                )
            )
