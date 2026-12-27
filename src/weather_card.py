from pathlib import Path
from string import Template

from weather_forecast import HourlyForecast, WeatherForecast

CHART_WIDTH = 744
CHART_HEIGHT = 430
HOUR_COUNT = 7
COLUMN_X_POSITIONS = tuple(54 + index * 106 for index in range(HOUR_COUNT))
TEMPERATURE_TOP = 105
TEMPERATURE_BOTTOM = 245
PRECIPITATION_BOTTOM = 390
PRECIPITATION_MAX_HEIGHT = 95


class WeatherCardRenderer:
    def __init__(self, forecast: WeatherForecast) -> None:
        self.forecast = forecast

    def render(self) -> str:
        template_path = Path(__file__).with_name("weather_card_template.html")
        template = Template(template_path.read_text(encoding="utf-8"))
        return template.substitute(
            date_label=self.forecast.start_time.strftime("%A, %-d %b").upper(),
            updated_time=self.forecast.generated_at.strftime("%H:%M"),
            weather_icon=self._weather_icon(
                self.forecast.dominant_weather_code
            ),
            chart_svg=self._render_chart(),
            day_minimum=self.forecast.today.minimum_temperature,
            day_maximum=self.forecast.today.maximum_temperature,
            day_precipitation=self.forecast.today.precipitation_probability,
        )

    def _render_chart(self) -> str:
        temperatures = [hour.temperature for hour in self.forecast.hours]
        feels_like = [hour.feels_like for hour in self.forecast.hours]
        all_temperatures = temperatures + feels_like
        minimum = min(all_temperatures)
        span = max(max(all_temperatures) - minimum, 1)

        temperature_points = tuple(
            (x, self._temperature_y(hour.temperature, minimum, span))
            for x, hour in zip(COLUMN_X_POSITIONS, self.forecast.hours)
        )
        feels_like_points = tuple(
            (x, self._temperature_y(hour.feels_like, minimum, span))
            for x, hour in zip(COLUMN_X_POSITIONS, self.forecast.hours)
        )
        temperature_line = self._format_points(temperature_points)
        feels_like_line = self._format_points(feels_like_points)
        columns = "\n".join(
            self._render_hour(index, hour, temperature_points[index], feels_like_points[index])
            for index, hour in enumerate(self.forecast.hours)
        )

        return f"""<svg width="{CHART_WIDTH}" height="{CHART_HEIGHT}" viewBox="0 0 {CHART_WIDTH} {CHART_HEIGHT}">
    <polyline points="{feels_like_line}" fill="none" stroke="#555" stroke-width="3" stroke-dasharray="6,5"/>
    <polyline points="{temperature_line}" fill="none" stroke="#000" stroke-width="4"/>
    {columns}
    <line x1="15" y1="{PRECIPITATION_BOTTOM}" x2="729" y2="{PRECIPITATION_BOTTOM}" stroke="#000" stroke-width="2"/>
  </svg>"""

    def _render_hour(
        self,
        index: int,
        hour: HourlyForecast,
        temperature_point: tuple[int, float],
        feels_like_point: tuple[int, float],
    ) -> str:
        x = COLUMN_X_POSITIONS[index]
        arrow_direction = (hour.wind_direction + 180) % 360
        bar_height = (
            hour.precipitation_probability / 100.0 * PRECIPITATION_MAX_HEIGHT
        )
        bar_y = PRECIPITATION_BOTTOM - bar_height
        feels_like_label = (
            f'<text x="{x}" y="{feels_like_point[1] + 22:.1f}" '
            'text-anchor="middle" font-size="17" font-weight="600" fill="#444">'
            f"{hour.feels_like}°</text>"
            if hour.feels_like != hour.temperature
            else ""
        )

        return f"""
    <line x1="{x}" y1="55" x2="{x}" y2="{PRECIPITATION_BOTTOM}" stroke="#e0e0e0" stroke-width="1" stroke-dasharray="3,3"/>
    <g transform="translate({x - 16}, 28)">
      <g transform="rotate({arrow_direction}, 0, 0)">
        <line x1="0" y1="8" x2="0" y2="-8" stroke="#000" stroke-width="2.5" stroke-linecap="round"/>
        <polyline points="-5,-3 0,-9 5,-3" fill="none" stroke="#000" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
      </g>
    </g>
    <text x="{x + 12}" y="34" text-anchor="middle" font-size="19" font-weight="700" fill="#000">{hour.wind_speed}</text>
    <rect x="{x - 28}" y="{bar_y:.1f}" width="56" height="{bar_height:.1f}" fill="#cccccc"/>
    <text x="{x}" y="{bar_y - 6:.1f}" text-anchor="middle" font-size="16" font-weight="700" fill="#000">{hour.precipitation_probability}%</text>
    <text x="{x}" y="418" text-anchor="middle" font-size="18" font-weight="700" fill="#000">{hour.time}</text>
    <circle cx="{temperature_point[0]:.1f}" cy="{temperature_point[1]:.1f}" r="5" fill="#000"/>
    <text x="{x}" y="{temperature_point[1] - 12:.1f}" text-anchor="middle" font-size="21" font-weight="800" fill="#000">{hour.temperature}°</text>
    <circle cx="{feels_like_point[0]:.1f}" cy="{feels_like_point[1]:.1f}" r="4" fill="#555"/>
    {feels_like_label}"""

    @staticmethod
    def _temperature_y(value: int, minimum: int, span: int) -> float:
        return TEMPERATURE_BOTTOM - ((value - minimum) / span) * (
            TEMPERATURE_BOTTOM - TEMPERATURE_TOP
        )

    @staticmethod
    def _format_points(points: tuple[tuple[int, float], ...]) -> str:
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)

    @staticmethod
    def _weather_icon(code: int) -> str:
        if code in (0, 1):
            return '<circle cx="22" cy="22" r="9" fill="none" stroke="#000" stroke-width="2.5"/><g stroke="#000" stroke-width="2.5" stroke-linecap="round"><line x1="22" y1="5" x2="22" y2="9"/><line x1="22" y1="35" x2="22" y2="39"/><line x1="5" y1="22" x2="9" y2="22"/><line x1="35" y1="22" x2="39" y2="22"/><line x1="10" y1="10" x2="13" y2="13"/><line x1="31" y1="31" x2="34" y2="34"/><line x1="34" y1="10" x2="31" y2="13"/><line x1="13" y1="31" x2="10" y2="34"/></g>'
        if code == 2:
            return '<circle cx="16" cy="16" r="7" fill="none" stroke="#000" stroke-width="2.5"/><path d="M14 33h19a7 7 0 0 0 1-13.9A9 9 0 0 0 17 17a7 7 0 0 0-3 16z" fill="#fff" stroke="#000" stroke-width="2.5" stroke-linejoin="round"/>'
        if code in (3, 45, 48):
            return '<path d="M12 32h21a7 7 0 0 0 1-13.9A9 9 0 0 0 17 15a8 8 0 0 0-5 17z" fill="none" stroke="#000" stroke-width="2.5" stroke-linejoin="round"/>'
        if code in (71, 73, 75, 77, 85, 86):
            return '<path d="M12 27h21a7 7 0 0 0 1-13.9A9 9 0 0 0 17 10a8 8 0 0 0-5 17z" fill="none" stroke="#000" stroke-width="2.5"/><g fill="#000"><circle cx="16" cy="33" r="2"/><circle cx="23" cy="36" r="2"/><circle cx="30" cy="33" r="2"/></g>'
        if code in (95, 96, 99):
            return '<path d="M12 26h21a7 7 0 0 0 1-13.9A9 9 0 0 0 17 9a8 8 0 0 0-5 17z" fill="none" stroke="#000" stroke-width="2.5"/><polyline points="23,26 19,33 24,33 21,40" fill="none" stroke="#000" stroke-width="2.5" stroke-linejoin="round"/>'
        return '<path d="M12 26h21a7 7 0 0 0 1-13.9A9 9 0 0 0 17 9a8 8 0 0 0-5 17z" fill="none" stroke="#000" stroke-width="2.5"/><g stroke="#000" stroke-width="2.5" stroke-linecap="round"><line x1="16" y1="31" x2="14" y2="37"/><line x1="23" y1="31" x2="21" y2="37"/><line x1="30" y1="31" x2="28" y2="37"/></g>'
