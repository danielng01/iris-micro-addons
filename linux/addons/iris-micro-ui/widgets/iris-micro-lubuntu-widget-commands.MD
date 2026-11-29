bash -c 'source "${XDG_CONFIG_HOME:-$HOME/.config}/iris-micro/settings.env"; printf "☀ %sK · %s%%\n" "${IRIS_TEMPERATURE:-3400}" "${IRIS_BRIGHTNESS:-80}"'
bash -c 'source "${XDG_CONFIG_HOME:-$HOME/.config}/iris-micro/settings.env"; printf "☀️ %sK · 🌙 %s%%\n" "${IRIS_TEMPERATURE:-3400}" "${IRIS_BRIGHTNESS:-80}"'

click
/usr/bin/env -C /home/danielng01/Desktop/iris-micro-ui python3 iris-micro-ui.py

wheel up
bash -c "source /home/danielng01/.config/iris-micro/settings.env; ((IRIS_TEMPERATURE+=500)); ((IRIS_TEMPERATURE>6500)) && IRIS_TEMPERATURE=6500; printf 'IRIS_TEMPERATURE=%s\nIRIS_BRIGHTNESS=%s\n' $IRIS_TEMPERATURE $IRIS_BRIGHTNESS > /home/danielng01/.config/iris-micro/settings.env; cd /home/danielng01/Desktop/iris-micro-ui; sh iris-micro.sh $IRIS_TEMPERATURE $IRIS_BRIGHTNESS"

wheel down
bash -c "source /home/danielng01/.config/iris-micro/settings.env; ((IRIS_TEMPERATURE-=500)); ((IRIS_TEMPERATURE<1000)) && IRIS_TEMPERATURE=1000; printf 'IRIS_TEMPERATURE=%s\nIRIS_BRIGHTNESS=%s\n' $IRIS_TEMPERATURE $IRIS_BRIGHTNESS > /home/danielng01/.config/iris-micro/settings.env; cd /home/danielng01/Desktop/iris-micro-ui; sh iris-micro.sh $IRIS_TEMPERATURE $IRIS_BRIGHTNESS"
