import math
import os
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import requests

TIME_ZONE = ZoneInfo("Europe/London")
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY_FIELDS = (
    "temperature_2m,apparent_temperature,precipitation_probability,"
    "weather_code,wind_speed_10m,wind_direction_10m"
)
DAILY_FIELDS = (
    "temperature_2m_max,temperature_2m_min,precipitation_probability_max"
)


def _required_coordinate(name: str, minimum: float, maximum: float) -> float:
    value = os.environ.get(name)
    if value is None or not value.strip():
        raise RuntimeError(f"Required environment variable {name} is not set")

    try:
        coordinate = float(value)
    except ValueError as error:
        raise ValueError(f"Environment variable {name} must be numeric") from error

    if not math.isfinite(coordinate) or not minimum <= coordinate <= maximum:
        raise ValueError(
            f"Environment variable {name} must be between {minimum} and {maximum}"
        )
    return coordinate


@dataclass(frozen=True)
class HourlyForecast:
    time: str
    temperature: int
    feels_like: int
    precipitation_probability: int
    weather_code: int
    wind_speed: int
    wind_direction: float


@dataclass(frozen=True)
class DailyForecast:
    minimum_temperature: int
    maximum_temperature: int
    precipitation_probability: int


@dataclass(frozen=True)
class WeatherForecast:
    generated_at: datetime
    start_time: datetime
    hours: tuple[HourlyForecast, ...]
    today: DailyForecast

    @property
    def dominant_weather_code(self) -> int:
        return max(hour.weather_code for hour in self.hours)

    @classmethod
    def from_api_response(
        cls, data: dict[str, Any], generated_at: datetime
    ) -> "WeatherForecast":
        start_time = None
        for hour in (0, 6, 9, 12, 15, 18):
            candidate = generated_at.replace(
                hour=hour, minute=0, second=0, microsecond=0
            )
            if candidate >= generated_at:
                start_time = candidate
                break

        if start_time is None:
            start_time = generated_at.replace(
                hour=0, minute=0, second=0, microsecond=0
            ) + timedelta(days=1)

        hourly = data["hourly"]
        start_string = start_time.strftime("%Y-%m-%dT%H:00")
        start_index = (
            hourly["time"].index(start_string)
            if start_string in hourly["time"]
            else 0
        )

        hours = tuple(
            HourlyForecast(
                time=hourly["time"][index].split("T")[1],
                temperature=round(hourly["temperature_2m"][index]),
                feels_like=round(hourly["apparent_temperature"][index]),
                precipitation_probability=int(
                    hourly["precipitation_probability"][index] or 0
                ),
                weather_code=hourly["weather_code"][index],
                wind_speed=round(hourly["wind_speed_10m"][index]),
                wind_direction=hourly["wind_direction_10m"][index],
            )
            for index in range(start_index, start_index + 7)
        )

        daily = data["daily"]
        today = DailyForecast(
            minimum_temperature=round(daily["temperature_2m_min"][0]),
            maximum_temperature=round(daily["temperature_2m_max"][0]),
            precipitation_probability=int(
                daily["precipitation_probability_max"][0] or 0
            ),
        )
        return cls(
            generated_at=generated_at,
            start_time=start_time,
            hours=hours,
            today=today,
        )


@dataclass(frozen=True)
class OpenMeteoClient:
    latitude: float
    longitude: float
    timezone: ZoneInfo = TIME_ZONE

    @classmethod
    def from_environment(cls) -> "OpenMeteoClient":
        return cls(
            latitude=_required_coordinate("WEATHER_LATITUDE", -90, 90),
            longitude=_required_coordinate("WEATHER_LONGITUDE", -180, 180),
        )

    def fetch(self) -> WeatherForecast:
        generated_at = datetime.now(self.timezone)
        response = requests.get(
            FORECAST_URL,
            params={
                "latitude": self.latitude,
                "longitude": self.longitude,
                "hourly": HOURLY_FIELDS,
                "daily": DAILY_FIELDS,
                "models": "ukmo_seamless",
                "wind_speed_unit": "mph",
                "timezone": self.timezone.key,
                "forecast_days": 2,
            },
            timeout=20,
        )
        response.raise_for_status()
        return WeatherForecast.from_api_response(response.json(), generated_at)
