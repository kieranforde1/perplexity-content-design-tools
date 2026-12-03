# A pull request the check stops

`en.json` is an invented strings file. In the pull request, one string changes:

```diff
   "settings.sharing.title": "Sharing",
-  "settings.sharing.help": "Turn on sharing to let your team see this project.",
+  "settings.sharing.help": "Enable sharing to let your team see this project.",
```

The check reads every string in the file and fails the pull request:

```text
$ python pplx-content/scripts/check_text.py examples/pr-demo/en.json
examples/pr-demo/en.json:settings.sharing.help:1: Don't use 'Enable', because 'turn on' is plainer and pairs with 'turn off'. Use 'turn on' or 'lets' instead.
$ echo $?
1
```

The author changes the word back, the check passes, and nothing else in the file is flagged.
`copy-check.yml` shows how to run it on every pull request that changes a strings file.
