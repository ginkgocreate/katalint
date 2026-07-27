# VHS script for the katalint before/after demo.
#
#   brew install vhs
#   vhs demo/demo.tape
#
# Produces demo/dist/katalint-demo.gif and demo/dist/katalint-demo.mp4.
# Run from the repository root.

Output demo/dist/katalint-demo.gif
Output demo/dist/katalint-demo.mp4

Set Shell zsh
Set FontSize 17
Set Width 1280
Set Height 860
Set Padding 28
Set Theme "Catppuccin Mocha"
Set TypingSpeed 35ms

Hide
Type "cd demo/before && clear" Enter
Show

Sleep 800ms

Type "# The task packet a coding agent was handed" Enter
Sleep 1s
Type "cat docs/agent/tasks/refactor-checkout.md" Enter
Sleep 4s

Type "katalint check" Enter
Sleep 6s

Type "clear" Enter
Sleep 500ms

Type "# Same task, after acting on those findings" Enter
Sleep 1s
Type "cd ../after" Enter
Sleep 500ms
Type "cat docs/agent/tasks/refactor-checkout.md" Enter
Sleep 6s

Type "katalint check" Enter
Sleep 1500ms
Type "echo exit=$?" Enter
Sleep 3s
