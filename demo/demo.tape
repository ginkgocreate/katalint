# VHS script for the katalint before/after demo.
#
#   brew install vhs
#   vhs demo/demo.tape
#
# Produces demo/dist/katalint-demo.gif and demo/dist/katalint-demo.mp4.
# Run from the repository root, with `katalint` on PATH.
#
# The `katalint check` output is piped through grep so the finding headlines
# fit on one screen; the pipe stays visible in the recording. Run the command
# without it to see the full messages and suggestions.

Output demo/dist/katalint-demo.gif
Output demo/dist/katalint-demo.mp4

Set Shell bash
Set FontSize 16
Set Width 1400
Set Height 1080
Set Padding 26
Set Theme "Catppuccin Mocha"
Set TypingSpeed 30ms

Hide
Type "cd demo/before && clear" Enter
Show

Sleep 800ms

Type "# What the coding agent was handed" Enter
Sleep 900ms
Type "cat docs/agent/tasks/refactor-checkout.md" Enter
Sleep 4s

Type 'katalint check | grep -E "^[^ ]|error |warning "' Enter
Sleep 1s
Type "echo exit=${PIPESTATUS[0]}" Enter
Sleep 6s

Type "clear" Enter
Sleep 400ms

Type "# Same repo, same work, after acting on those findings" Enter
Sleep 900ms
Type "cd ../after" Enter
Sleep 400ms
Type "cat docs/agent/tasks/refactor-checkout.md" Enter
Sleep 6s

Type "katalint check" Enter
Sleep 1200ms
Type "echo exit=$?" Enter
Sleep 3500ms
