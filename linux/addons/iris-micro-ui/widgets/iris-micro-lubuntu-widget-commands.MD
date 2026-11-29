bash -c 'source "${XDG_CONFIG_HOME:-$HOME/.config}/iris-micro/settings.env"; printf "☀ %sK · %s%%\n" "${IRIS_TEMPERATURE:-3400}" "${IRIS_BRIGHTNESS:-80}"'
bash -c 'source "${XDG_CONFIG_HOME:-$HOME/.config}/iris-micro/settings.env"; printf "☀️ %sK · 🌙 %s%%\n" "${IRIS_TEMPERATURE:-3400}" "${IRIS_BRIGHTNESS:-80}"'

click
/usr/bin/env -C /home/danielng01/Desktop/iris-micro-ui python3 iris-micro-ui.py

wheel up
bash -c "source ~/.config/iris-micro/settings.env; ((IRIS_TEMPERATURE+=500)); ((IRIS_TEMPERATURE>6500)) && IRIS_TEMPERATURE=6500; declare -p IRIS_TEMPERATURE IRIS_BRIGHTNESS | sed 's/^declare -- //' > ~/.config/iris-micro/settings.env; cd ~/Desktop/iris-micro-ui; sh iris-micro.sh \$IRIS_TEMPERATURE \$IRIS_BRIGHTNESS"

wheel down
bash -c "source ~/.config/iris-micro/settings.env; ((IRIS_TEMPERATURE-=500)); ((IRIS_TEMPERATURE<1000)) && IRIS_TEMPERATURE=1000; declare -p IRIS_TEMPERATURE IRIS_BRIGHTNESS | sed 's/^declare -- //' > ~/.config/iris-micro/settings.env; cd ~/Desktop/iris-micro-ui; sh iris-micro.sh \$IRIS_TEMPERATURE \$IRIS_BRIGHTNESS"
