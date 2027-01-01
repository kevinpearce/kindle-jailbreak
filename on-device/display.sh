#!/bin/sh

export TZ="GMT0BST,M3.5.0/1,M10.5.0"
PATH="/usr/sbin:$PATH"
export PATH

USER="kevinpearce"
REPO="kindle-jailbreak"
URL="https://github.com/${USER}/${REPO}/releases/download/latest/display.png"
IMG="/tmp/display.png"
DOWNLOAD="/tmp/display.png.tmp"
LOG="/mnt/us/debug.log"

sleep 45
echo "=== Boot $(date) ===" >> "$LOG"

/etc/init.d/framework stop
/etc/init.d/powerd stop

update_weather() {
    echo "Refresh started at $(date)" >> "$LOG"

    # 1. Enable Wi-Fi and wait up to 20s for connection
    lipc-set-prop com.lab126.wifid enable 1
    WAIT=0
    while [ $WAIT -lt 20 ]; do
        if ip route | grep -q default; then
            break
        fi
        sleep 1
        WAIT=$((WAIT + 1))
    done

    # 2. Update system clock & sync hardware RTC clock
    if ntpdate -s pool.ntp.org >> "$LOG" 2>&1; then
        hwclock -w >> "$LOG" 2>&1
    fi

    # 3. Pull image from GitHub and draw to screen
    if /mnt/us/usbnet/bin/curl -f -L -s \
        -H "Cache-Control: no-cache" \
        -H "Pragma: no-cache" \
        "${URL}?refresh=$(date +%s)" \
        -o "$DOWNLOAD" >> "$LOG" 2>&1 && [ -s "$DOWNLOAD" ] && mv "$DOWNLOAD" "$IMG"; then
        if eips -c && eips -g "$IMG"; then
            echo "Image downloaded ($(wc -c < "$IMG") bytes) and drawn at $(date)" >> "$LOG"
        else
            echo "Image downloaded, but display failed at $(date)" >> "$LOG"
        fi
    else
        rm -f "$DOWNLOAD"
        echo "Image download or install failed at $(date)" >> "$LOG"
    fi

    # 4. Check battery level & warn if <= 10%
    BAT=$(gasgauge-info -s | tr -d '%')
    echo "Battery: ${BAT}%" >> "$LOG"
    if [ -n "$BAT" ] && [ "$BAT" -le 10 ]; then
        eips 2 38 "LOW BATTERY: ${BAT}% - PLEASE CHARGE"
    fi

    # Disable Wi-Fi and let the radio power down
    lipc-set-prop com.lab126.wifid enable 0
    sleep 3
}

seconds_until_next_hour() {
    MIN=$(date +%M | sed 's/^0//')
    SEC=$(date +%S | sed 's/^0//')
    [ -z "$MIN" ] && MIN=0
    [ -z "$SEC" ] && SEC=0
    SLEEP_SEC=$(( ((60 - MIN) * 60) - SEC ))
    [ "$SLEEP_SEC" -lt 1 ] && SLEEP_SEC=1
    echo "$SLEEP_SEC"
}

while :; do
    update_weather
    SLEEP_SEC=$(seconds_until_next_hour)
    echo "Waiting ${SLEEP_SEC}s until the next hourly refresh at the top of the hour" >> "$LOG"
    sleep "$SLEEP_SEC"
done
