#!/bin/sh

# Force London time (GMT in winter, automatic BST switch last Sunday of March/October)
export TZ="GMT0BST,M3.5.0/1,M10.5.0"

URL="https://github.com/kevinpearce/kindle-jailbreak/releases/download/latest/display.png"
IMG="/tmp/display.png"

# Wait 45 seconds on boot so system services finish starting
sleep 45

# Stop Amazon UI & power daemon so screensavers never overwrite the display
/etc/init.d/framework stop
/etc/init.d/powerd stop

while true; do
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

    # 2. Update system clock (UTC) & sync hardware RTC clock
    if ntpdate -s pool.ntp.org; then
        hwclock -w
    fi

    # 3. Pull image from GitHub and draw to screen
    if /mnt/us/usbnet/bin/curl -f -L -s "$URL" -o "$IMG"; then
        eips -c
        eips -g "$IMG"
    fi

    # 4. Check battery level via hardware gas gauge & warn if <= 10%
    BAT=$(gasgauge-info -s | tr -d '%')
    if [ -n "$BAT" ] && [ "$BAT" -le 10 ]; then
        eips 2 38 "LOW BATTERY: ${BAT}% - PLEASE CHARGE"
    fi

    # 5. Disable Wi-Fi
    lipc-set-prop com.lab126.wifid enable 0
    sleep 2

    # 6. Calculate exact seconds until next London 00:00, 06:00, 12:00, or 18:00
    HOUR=$(date +%H | sed 's/^0//')
    MIN=$(date +%M | sed 's/^0//')
    SEC=$(date +%S | sed 's/^0//')
    [ -z "$HOUR" ] && HOUR=0
    [ -z "$MIN" ] && MIN=0
    [ -z "$SEC" ] && SEC=0

    MIN_OF_DAY=$(( (HOUR * 60) + MIN ))

    # Next target minute of day: 360 (06:00), 720 (12:00), 1080 (18:00), or 1440 (00:00)
    TARGET_MIN=1440
    for T in 360 720 1080 1440; do
        if [ $MIN_OF_DAY -lt $T ]; then
            TARGET_MIN=$T
            break
        fi
    done

    SLEEP_SEC=$(( ((TARGET_MIN - MIN_OF_DAY) * 60) - SEC ))
    [ $SLEEP_SEC -lt 60 ] && SLEEP_SEC=60

    # 7. Deep sleep until next wake slot
    rtcwake -d /dev/rtc1 -m mem -s $SLEEP_SEC
done
EOF