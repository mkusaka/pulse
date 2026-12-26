# Source after configuring the interactive keymap.
[[ -o interactive ]] || return 0
autoload -Uz add-zsh-hook
zmodload -F zsh/stat b:zstat || return 1
zmodload zsh/system || return 1

typeset -g _pulse_file="${XDG_DATA_HOME:-$HOME/.local/share}/pulse/history"
typeset -g _pulse_bin="${${(%):-%x}:A:h:h}/pulse"

_pulse_private() {
  emulate -L zsh
  local -A info
  [[ -O $1 && ! -L $1 ]] && zstat -H info -- "$1" &&
    (( (info[mode] & 8#77) == 0 ))
}

_pulse_init() {
  emulate -L zsh
  local dir=${_pulse_file:h}
  [[ -x $_pulse_bin && $dir == /* ]] || return 1
  (umask 077; command mkdir -p -- "$dir") || return 1
  [[ -d $dir ]] && _pulse_private "$dir" || return 1
  if [[ ! -e $_pulse_file ]]; then
    (umask 077; setopt noclobber; : > "$_pulse_file") 2>/dev/null
  fi
  [[ -f $_pulse_file ]] && _pulse_private "$_pulse_file"
}

_pulse_record() {
  emulate -L zsh
  local fd
  [[ -n $1 && $1 != [[:space:]]* && -f $_pulse_file ]] || return 0
  _pulse_private "${_pulse_file:h}" && _pulse_private "$_pulse_file" || return 0
  sysopen -a -o nofollow -u fd -- "$_pulse_file" || return 0
  {
    builtin printf '%s\t%s' "$PWD" "$1" | "$_pulse_bin" record >&$fd
  } always {
    exec {fd}>&-
  }
  return 0
}

_pulse_search() {
  emulate -L zsh
  local scope=$1 query=$BUFFER key seq data action pasted
  setopt localtraps
  trap "return 0" INT
  local -a hits display
  local -i index=1 start i dirty=1
  _pulse_private "${_pulse_file:h}" && _pulse_private "$_pulse_file" || return 0
  {
    while true; do
      if (( dirty )); then
        data=$(builtin printf '%s\t%s' "$PWD" "$query" |
          "$_pulse_bin" search "$scope" "$_pulse_file") || return 0
        hits=("${(@f)data}")
        [[ -n $data ]] || hits=()
        index=1
        dirty=0
      fi
      display=()
      start=$(( index > 6 ? index - 5 : 1 ))
      for (( i=start; i<=${#hits} && i<start+6; i++ )); do
        if (( i == index )); then
          display+=("> ${hits[i]}")
        else
          display+=("  ${hits[i]}")
        fi
      done
      zle -R "pulse [$scope] $query  ($#hits)" "${display[@]}"
      # Poll before reading so a restarted syscall cannot swallow SIGINT.
      while ! read -t 0.2 -k 1 -s -r key; do
        [[ -t 0 && -o zle ]] || return 0
      done
      case $key in
        $'\x12')
          if [[ $scope == global ]]; then scope=directory; else scope=global; fi
          dirty=1 ;;
        $'\e')
          read -rsk 1 -t 0.1 seq || return 0
          [[ $seq == '[' || $seq == O ]] || return 0
          read -rsk 1 -t 0.1 seq || return 0
          case $seq in
            A) (( index > 1 )) && (( index-- )) ;;
            B) (( index < $#hits )) && (( index++ )) ;;
            2)
              # Consume bracketed paste as query text, never as shell input.
              read -rsk 3 -t 0.1 seq || return 0
              [[ $seq == '00~' ]] || return 0
              zle .bracketed-paste pasted || return 0
              if [[ $pasted != *[[:cntrl:]]* ]]; then
                query+=$pasted
                dirty=1
              fi ;;
            *) return 0 ;;
          esac ;;
        $'\x03') return 0 ;;
        $'\x7f'|$'\b') query=${query%?}; dirty=1 ;;
        $'\r'|$'\n'|$'\t')
          (( $#hits )) || return 0
          BUFFER=$hits[index]
          CURSOR=$#BUFFER
          [[ $key == $'\t' ]] || action=run
          break ;;
        [[:print:]]) query+=$key; dirty=1 ;;
      esac
    done
  } always {
    zle -Rc
    zle redisplay
  }
  [[ $action != run ]] || zle accept-line
}

_pulse_global() { _pulse_search global }
_pulse_directory() { _pulse_search directory }
_pulse_init || { print -u2 'Pulse requires a built binary and private history storage.'; return 1; }
add-zsh-hook preexec _pulse_record
zle -N _pulse_global
zle -N _pulse_directory
bindkey '^R' _pulse_global
bindkey '^[[A' _pulse_directory
bindkey '^[OA' _pulse_directory
