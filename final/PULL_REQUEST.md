# Pull Request to the course repository

The deliverables ask to fork https://github.com/turhansultan/INF528, add the project in a separate folder
and open a Pull Request.

**Status (21 December 2026):** the course repository has no commits yet, and GitHub refuses to fork it:

```
$ gh repo fork turhansultan/INF528 --clone=false
failed to fork: HTTP 403: The repository exists, but it contains no Git content.
Empty repositories cannot be forked.
```

A Pull Request needs a common history with the original repository, so it cannot be opened until the
course repository has a first commit. Everything is ready for it: the project lives in the public repository
https://github.com/emrecalisir/inf528-little-prince-kg (folder `final/`), and as soon as the course repository
has a first commit the folder will be added as `Topic7_The_Little_Prince/` in a fork and the Pull Request link
will be added here.
