from pathlib import Path

from playwright.sync_api import sync_playwright

from weather_card import WeatherCardRenderer
from weather_forecast import OpenMeteoClient


def generate_weather(output_directory: Path = Path(".")) -> None:
    forecast = OpenMeteoClient.from_environment().fetch()
    image_path = output_directory / "landscape.png"
    html = WeatherCardRenderer(forecast).render()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 800, "height": 600})
            page.set_content(html)
            page.screenshot(path=str(image_path))
        finally:
            browser.close()


if __name__ == "__main__":
    generate_weather()
