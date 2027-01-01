# Kindle weather display

This project turns a jailbroken Kindle into a weather display. GitHub Actions generates a 600×800, 8-bit grayscale forecast image from Open-Meteo; the [on-device script](../on-device/display.sh) downloads and displays it on a schedule.

![Example generated weather forecast image](landscape.png)

Forecast data comes from Open-Meteo's UKMO Seamless API, based on the Met Office's Unified Model. See the [Open-Meteo UKMO API documentation](https://open-meteo.com/en/docs/ukmo-api) and the [Met Office Unified Model overview](https://www.metoffice.gov.uk/research/approach/modelling-systems/unified-model).

## What's in the image

The 600×800 grayscale image presents the local forecast at a glance:

- **Header:** the forecast date, a weather-condition icon, and the time the image was generated. Times use Europe/London.
- **Hourly chart:** seven hourly forecasts, with the time shown below each column. The solid line shows temperature and the dashed line shows "feels like" temperature; both are in °C.
- **Hourly conditions:** each column shows wind speed in mph with an arrow for wind direction, plus precipitation probability as a percentage and a proportional bar.
- **Daily summary:** the day's forecast low and high temperatures in °C and the maximum precipitation probability for the day.

## Generate and publish

The [workflow](../.github/workflows/generate-weather.yml) is triggered hourly by [cron-job.org](https://cron-job.org), which dispatches it at 45 minutes past the hour Europe/London time. To configure it, add `WEATHER_LATITUDE` and `WEATHER_LONGITUDE` as repository Actions secrets. You can also run it manually from the Actions tab.

Each run replaces the `latest` release asset:

```text
https://github.com/kevinpearce/kindle-jailbreak/releases/download/latest/display.png
```

## Generate locally

Requires Python 3 and Playwright's Chromium browser. The generator writes `landscape.png` in the current directory.

```bash
cd src
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium

export WEATHER_LATITUDE=45.564234
export WEATHER_LONGITUDE=3.918767

python generate_weather.py
```

## Run on a Kindle

Requires a Kindle with jailbreak, USBNetwork, and Wi-Fi configured. See [Kindle Modding](https://kindlemodding.org) for device setup. Copy the script to the Kindle and run it over SSH:

```bash
scp on-device/display.sh root@<kindle-ip>:/mnt/us/display.sh
ssh root@<kindle-ip> 'chmod +x /mnt/us/display.sh && /mnt/us/display.sh'
```

The script stops the Kindle framework and power daemon so the screen saver cannot overwrite the image. It draws the downloaded image at startup and refreshes it at the top of every hour, enabling Wi-Fi only for each fetch. It does not use RTC alarms or suspend/wake scheduling, and the Kindle will not suspend while these services are stopped. Keep the SSH session open while running it in the foreground. If the script stops, the framework and power daemon remain stopped until restarted or the Kindle is rebooted. Start the script again after a reboot.
