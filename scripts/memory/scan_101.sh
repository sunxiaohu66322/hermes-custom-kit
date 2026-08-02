#!/bin/bash
# scan_101.sh - scan code projects on 101 node (Linux)
# Output: /tmp/project_inventory_101.json (JSON to stdout)

set -u

TARGET="/home/simon/SimonApp"
NOW_EPOCH=$(date +%s)

EXCLUDE_NAMES="node_modules .venv venv __pycache__ .git .pytest_cache dist build .cache .next .nuxt target vendor site-packages"

# extensions -> language
ext_to_lang() {
    case "$1" in
        .py)   echo "Python" ;;
        .js)   echo "JavaScript" ;;
        .mjs)  echo "JavaScript" ;;
        .cjs)  echo "JavaScript" ;;
        .ts)   echo "TypeScript" ;;
        .tsx)  echo "TypeScript" ;;
        .jsx)  echo "JavaScript" ;;
        .php)  echo "PHP" ;;
        .go)   echo "Go" ;;
        .rs)   echo "Rust" ;;
        .vue)  echo "Vue" ;;
        *)     echo "" ;;
    esac
}

# build find prune args
build_prunes() {
    local prunes=""
    for n in $EXCLUDE_NAMES; do
        prunes="$prunes -name $n -prune -o"
    done
    echo "$prunes"
}

is_code_project() {
    local d="$1"
    # check markers
    for m in package.json requirements.txt pyproject.toml go.mod Cargo.toml composer.json setup.py; do
        [ -f "$d/$m" ] && return 0
    done
    # check top-level code files
    local f
    for f in "$d"/*.py "$d"/*.js "$d"/*.ts "$d"/*.tsx "$d"/*.jsx "$d"/*.php "$d"/*.go "$d"/*.rs "$d"/*.vue "$d"/*.mjs "$d"/*.cjs; do
        if [ -f "$f" ]; then return 0; fi
    done
    return 1
}

# main scan
PRUNES=$(build_prunes)

echo "{\"generated_at\":\"$(date '+%Y-%m-%d %H:%M:%S')\",\"node\":\"101-remote\",\"projects\":["
FIRST=1

if [ -d "$TARGET" ]; then
    for child in "$TARGET"/*/; do
        [ -d "$child" ] || continue
        bname=$(basename "$child")
        # skip excluded
        skip=0
        for n in $EXCLUDE_NAMES; do
            if [ "$bname" = "$n" ]; then skip=1; break; fi
        done
        [ $skip -eq 1 ] && continue

        if ! is_code_project "$child"; then
            continue
        fi

        # count code files and find latest mtime
        lang_count=""
        total=0
        latest=0
        latest_iso=""

        # use find to list code files
        while IFS= read -r -d '' f; do
            ext="${f##*.}"
            case "$ext" in
                py) lang="Python"; ext_key=".py" ;;
                js) lang="JavaScript"; ext_key=".js" ;;
                mjs) lang="JavaScript"; ext_key=".mjs" ;;
                cjs) lang="JavaScript"; ext_key=".cjs" ;;
                ts) lang="TypeScript"; ext_key=".ts" ;;
                tsx) lang="TypeScript"; ext_key=".tsx" ;;
                jsx) lang="JavaScript"; ext_key=".jsx" ;;
                php) lang="PHP"; ext_key=".php" ;;
                go) lang="Go"; ext_key=".go" ;;
                rs) lang="Rust"; ext_key=".rs" ;;
                vue) lang="Vue"; ext_key=".vue" ;;
                *) lang=""; ext_key="" ;;
            esac
            [ -z "$ext_key" ] && continue
            total=$((total+1))
            # mtime
            mtime_epoch=$(stat -c %Y "$f" 2>/dev/null || echo 0)
            if [ "$mtime_epoch" -gt "$latest" ]; then
                latest=$mtime_epoch
            fi
            # language count (simple: increment by re-counting)
        done < <(find "$child" $PRUNES -type f \( -name '*.py' -o -name '*.js' -o -name '*.mjs' -o -name '*.cjs' -o -name '*.ts' -o -name '*.tsx' -o -name '*.jsx' -o -name '*.php' -o -name '*.go' -o -name '*.rs' -o -name '*.vue' \) -print0 2>/dev/null)

        if [ "$total" -eq 0 ]; then continue; fi

        # compute primary language by counting each ext
        py_c=$(find "$child" $PRUNES -type f -name '*.py' 2>/dev/null | wc -l)
        js_c=$(find "$child" $PRUNES -type f \( -name '*.js' -o -name '*.mjs' -o -name '*.cjs' -o -name '*.jsx' \) 2>/dev/null | wc -l)
        ts_c=$(find "$child" $PRUNES -type f \( -name '*.ts' -o -name '*.tsx' \) 2>/dev/null | wc -l)
        php_c=$(find "$child" $PRUNES -type f -name '*.php' 2>/dev/null | wc -l)
        go_c=$(find "$child" $PRUNES -type f -name '*.go' 2>/dev/null | wc -l)
        rs_c=$(find "$child" $PRUNES -type f -name '*.rs' 2>/dev/null | wc -l)
        vue_c=$(find "$child" $PRUNES -type f -name '*.vue' 2>/dev/null | wc -l)

        # pick max
        primary="Python"; maxv=$py_c
        if [ $js_c -gt $maxv ]; then primary="JavaScript"; maxv=$js_c; fi
        if [ $ts_c -gt $maxv ]; then primary="TypeScript"; maxv=$ts_c; fi
        if [ $php_c -gt $maxv ]; then primary="PHP"; maxv=$php_c; fi
        if [ $go_c -gt $maxv ]; then primary="Go"; maxv=$go_c; fi
        if [ $rs_c -gt $maxv ]; then primary="Rust"; maxv=$rs_c; fi
        if [ $vue_c -gt $maxv ]; then primary="Vue"; maxv=$vue_c; fi

        if [ "$latest" -eq 0 ]; then
            latest_iso="1970-01-01 00:00:00"
            days=99999
            active="dormant"
        else
            latest_iso=$(date -d "@$latest" '+%Y-%m-%d %H:%M:%S' 2>/dev/null || echo "")
            days=$(( (NOW_EPOCH - latest) / 86400 ))
            if [ $days -le 30 ]; then active="active"
            elif [ $days -le 90 ]; then active="maintaining"
            else active="dormant"
            fi
        fi

        # codegraph?
        cg="false"
        [ -d "$child/.codegraph" ] && cg="true"

        # escape path for JSON (basic)
        jpath=$(printf '%s' "$child" | sed 's/\\/\\\\/g; s/"/\\"/g')

        if [ $FIRST -eq 0 ]; then echo ","; fi
        FIRST=0
        printf '{"path":"%s","node":"101-remote","language":"%s","last_modified":"%s","days_since_modified":%s,"active":"%s","codegraph_indexed":%s,"file_count":%s}' \
            "$jpath" "$primary" "$latest_iso" "$days" "$active" "$cg" "$total"
    done
fi

echo ""
echo "]}"
