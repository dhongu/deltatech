The module has no settings. After it is installed, its two rules apply to the search bars of the
website: suggestions are requested 0.8 seconds after the visitor stops typing, and only for terms of
at least 4 characters.

**1. A short term does not request suggestions**

The visitor clicks the magnifying glass in the header and types `ser`. With 3 characters, no request
is sent and no suggestion is shown. **Enter** still opens the results page, whatever the length.

![Search opened from the website header: the term ser in the highlighted search bar, with no suggestions below](static/description/en/01_termen_scurt.png)

**2. Suggestions from 4 characters**

With `servicii`, one request is sent after the pause and the suggestions are listed below the bar.
When the term is deleted or shortened below 4 characters, the list closes after the same pause and
stays closed, even if the answer for the old term arrives later.

![The same search with the term servicii: the highlighted list below the bar shows three suggested pages](static/description/en/02_sugestii.png)
