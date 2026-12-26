# Optional development entry point when running from a checkout.
[[ -o interactive ]] || return 0
path=("${${(%):-%x}:A:h:h}" $path)
eval "$(command pulse init zsh)"
