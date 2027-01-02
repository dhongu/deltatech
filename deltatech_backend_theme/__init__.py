from . import models


def uninstall_hook(env):
    """Remove the records of the logo palettes: they are created at runtime, without an XML ID."""
    env["res.company"].with_context(active_test=False).search([])._unlink_backend_theme()
