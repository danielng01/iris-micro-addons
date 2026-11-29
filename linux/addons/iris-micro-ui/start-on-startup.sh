#!/bin/sh

set -e

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
XSETUP="/usr/share/sddm/scripts/Xsetup"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/iris-micro"
ENV_FILE="$CONFIG_DIR/settings.env"
CURRENT_USER="$(id -un)"

# Before login
sudo sed -i '/# BEGIN IRIS MICRO/,/# END IRIS MICRO/d' "$XSETUP"

sudo tee -a "$XSETUP" > /dev/null <<EOF

# BEGIN IRIS MICRO
(
    IRIS_TEMPERATURE=3400
    IRIS_BRIGHTNESS=80

    if [ -f "$ENV_FILE" ]; then
        TEMP=\$(sed -n 's/^IRIS_TEMPERATURE=//p' "$ENV_FILE")
        BRIGHT=\$(sed -n 's/^IRIS_BRIGHTNESS=//p' "$ENV_FILE")

        case "\$TEMP" in
            ''|*[!0-9]*) ;;
            *) IRIS_TEMPERATURE="\$TEMP" ;;
        esac

        case "\$BRIGHT" in
            ''|*[!0-9]*) ;;
            *) IRIS_BRIGHTNESS="\$BRIGHT" ;;
        esac
    fi

    cd "$BASE_DIR" && runuser -u "$CURRENT_USER" -- \
        sh iris-micro.sh \
        "\$IRIS_TEMPERATURE" \
        "\$IRIS_BRIGHTNESS"
)
# END IRIS MICRO
EOF

# After login
mkdir -p "$HOME/.config/autostart"

cat > "$HOME/.config/autostart/iris-micro.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Iris Micro
Exec=python3 "$BASE_DIR/iris-micro-ui.py"
Path=$BASE_DIR
Terminal=false
Hidden=false
EOF

echo "Iris Micro startup installed successfully."
