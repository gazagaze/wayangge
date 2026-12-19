close_terminal(){
  if [ "${WY_KEEP:-0}" = "1" ]; then
    echo; read -rp "enter buat nutup... " _
    return 0
  fi
  printf '\033[2mnutup terminal...\033[0m\n'; sleep 0.4
  local pid=$$ c n=0
  while [ "$n" -lt 8 ]; do
    n=$((n+1))
    pid=$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')
    if [ -z "$pid" ] || [ "$pid" -le 1 ]; then break; fi
    c=$(ps -o comm= -p "$pid" 2>/dev/null)
    case "$c" in
      bash|sh|zsh|dash|-bash|-zsh|sudo|env|python3*|node|timeout) continue ;;
      *) kill -TERM "$pid" 2>/dev/null; return 0 ;;
    esac
  done
  kill -TERM "$PPID" 2>/dev/null
}
