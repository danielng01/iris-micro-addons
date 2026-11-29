#!/bin/sh

set -e

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
XSETUP="/usr/share/sddm/scripts/Xsetup"

# Before login
sudo sed -i '/# BEGIN IRIS MICRO/,/# END IRIS MICRO/d' "$XSETUP"

sudo tee -a "$XSETUP" > /dev/null <<EOF

# BEGIN IRIS MICRO
(
    if [ -f /etc/iris-micro/settings.env ]; then
        . /etc/iris-micro/settings.env
    fi

    cd "$BASE_DIR" && sh iris-micro.sh \
        "\${IRIS_TEMPERATURE:-3400}" \
        "\${IRIS_BRIGHTNESS:-80}"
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
