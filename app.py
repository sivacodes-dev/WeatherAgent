import os
import time
import logging
import smtplib
import html
import requests

from datetime import datetime
from zoneinfo import ZoneInfo
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from groq import Groq


# ==========================================================
# CONFIGURATION
# ==========================================================

APP_NAME = "Weather Travel Assistant"
TIME_ZONE = "Asia/Kolkata"

LATITUDE = None
LONGITUDE = None
LOCATION_NAME = "My Location"

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

PREFERRED_MODEL = "openai/gpt-oss-120b"
WEATHER_API = "https://api.open-meteo.com/v1/forecast"


# ==========================================================
# LOGGING
# ==========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger(__name__)


# ==========================================================
# TIMEZONE
# ==========================================================

def get_timezone():
    try:
        return ZoneInfo(TIME_ZONE)
    except Exception as error:
        raise RuntimeError(
            "Timezone database unavailable. Run: "
            "python -m pip install tzdata"
        ) from error


# ==========================================================
# GROQ CONNECTION
# ==========================================================

def connect_groq():

    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Set it in PowerShell."
        )

    client = Groq(api_key=GROQ_API_KEY)

    print("\nChecking available Groq models...")

    models_response = client.models.list()

    available_models = [
        model.id for model in models_response.data
    ]

    if PREFERRED_MODEL in available_models:
        model = PREFERRED_MODEL

    else:
        excluded = (
            "whisper", "guard", "tts", "playai",
            "embed", "safeguard", "orpheus"
        )

        suitable_models = [
            name for name in available_models
            if not any(word in name.lower() for word in excluded)
        ]

        if not suitable_models:
            raise RuntimeError("No suitable Groq model found.")

        model = suitable_models[0]

    print(f"Selected model: {model}")
    print("Testing the selected model...")

    completion = client.chat.completions.create(
        model=model,
        messages=[{
            "role": "user",
            "content": "Reply with the word OK."
        }],
        max_completion_tokens=1024,
        reasoning_effort="low"
    )

    answer = completion.choices[0].message.content

    if not answer or not answer.strip():
        raise RuntimeError(
            "Groq returned an empty response. "
            f"Finish reason: {completion.choices[0].finish_reason}"
        )

    print("Groq connection successful.")

    return client, model


# ==========================================================
# USER LOCATION
# ==========================================================

def get_location():

    global LATITUDE, LONGITUDE, LOCATION_NAME

    print("\n========== LOCATION SETUP ==========")

    if LATITUDE is None or LONGITUDE is None:

        LATITUDE = float(
            input("Enter latitude: ").strip()
        )

        LONGITUDE = float(
            input("Enter longitude: ").strip()
        )

    LOCATION_NAME = (
        input("Enter location name [My Location]: ").strip()
        or "My Location"
    )

    print(f"\nLocation: {LOCATION_NAME}")
    print(f"Latitude: {LATITUDE}")
    print(f"Longitude: {LONGITUDE}")


# ==========================================================
# WEATHER INFORMATION
# ==========================================================

def get_weather():

    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,

        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "apparent_temperature",
            "precipitation",
            "weather_code",
            "wind_speed_10m",
            "wind_gusts_10m",
            "cloud_cover",
            "surface_pressure"
        ],

        "hourly": [
            "temperature_2m",
            "precipitation_probability",
            "precipitation",
            "weather_code",
            "wind_speed_10m",
            "visibility"
        ],

        "daily": [
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_probability_max",
            "precipitation_sum",
            "weather_code",
            "sunrise",
            "sunset",
            "uv_index_max",
            "wind_speed_10m_max"
        ],

        "timezone": TIME_ZONE,
        "forecast_days": 1,
        "forecast_hours": 24
    }

    response = requests.get(
        WEATHER_API,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


# ==========================================================
# WEATHER DESCRIPTION
# ==========================================================

def weather_description(code):

    descriptions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        80: "Rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        95: "Thunderstorm",
        96: "Thunderstorm with hail",
        99: "Severe thunderstorm"
    }

    return descriptions.get(code, "Unknown weather")


def safe_value(value, unit="", default="N/A"):

    if value is None:
        return default

    return f"{value}{unit}"


# ==========================================================
# NEXT 12 HOURS
# ==========================================================

def get_next_12_hours(data):

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])

    now = datetime.now(get_timezone())

    rows = []

    for index, time_value in enumerate(times):

        forecast_time = datetime.fromisoformat(
            time_value
        ).replace(tzinfo=get_timezone())

        if forecast_time < now.replace(
            minute=0,
            second=0,
            microsecond=0
        ):
            continue

        def item(key):

            values = hourly.get(key, [])

            return values[index] if index < len(values) else None

        visibility = item("visibility")

        rows.append({
            "time": forecast_time.strftime("%I:%M %p"),
            "condition": weather_description(item("weather_code")),
            "temperature": safe_value(item("temperature_2m"), " °C"),
            "rain_chance": safe_value(item("precipitation_probability"), "%"),
            "rain": safe_value(item("precipitation"), " mm"),
            "wind": safe_value(item("wind_speed_10m"), " km/h"),
            "visibility": (
                f"{visibility / 1000:.1f} km"
                if visibility is not None else "N/A"
            )
        })

        if len(rows) == 12:
            break

    return rows


# ==========================================================
# BUILD REPORT DATA
# ==========================================================

def build_report_data(data, travel_advice):

    current = data["current"]
    daily = data["daily"]

    current_conditions = {
        "condition": weather_description(current["weather_code"]),
        "temperature": safe_value(current.get("temperature_2m"), " °C"),
        "feels_like": safe_value(current.get("apparent_temperature"), " °C"),
        "humidity": safe_value(current.get("relative_humidity_2m"), "%"),
        "rain": safe_value(current.get("precipitation"), " mm"),
        "wind": safe_value(current.get("wind_speed_10m"), " km/h"),
        "gusts": safe_value(current.get("wind_gusts_10m"), " km/h"),
        "cloud": safe_value(current.get("cloud_cover"), "%"),
        "pressure": safe_value(current.get("surface_pressure"), " hPa")
    }

    today = {
        "condition": weather_description(daily["weather_code"][0]),
        "high": safe_value(daily["temperature_2m_max"][0], " °C"),
        "low": safe_value(daily["temperature_2m_min"][0], " °C"),
        "rain_chance": safe_value(
            daily["precipitation_probability_max"][0], "%"
        ),
        "rain_total": safe_value(daily["precipitation_sum"][0], " mm"),
        "uv": safe_value(daily["uv_index_max"][0]),
        "max_wind": safe_value(daily["wind_speed_10m_max"][0], " km/h"),
        "sunrise": daily["sunrise"][0].split("T")[-1],
        "sunset": daily["sunset"][0].split("T")[-1]
    }

    return {
        "location": LOCATION_NAME,
        "coordinates": f"{LATITUDE}, {LONGITUDE}",
        "observed_at": current.get("time", "N/A"),
        "generated_at": datetime.now(
            get_timezone()
        ).strftime("%d %b %Y, %I:%M %p"),
        "current": current_conditions,
        "today": today,
        "hourly": get_next_12_hours(data),
        "travel_advice": travel_advice
    }


# ==========================================================
# GROQ TRAVEL ADVICE
# ==========================================================

def generate_travel_advice(client, model, report_data):

    current = report_data["current"]
    today = report_data["today"]

    prompt = f"""
Create a concise travel guidance section using only these facts.

Location: {report_data['location']}
Current condition: {current['condition']}
Temperature: {current['temperature']}
Feels like: {current['feels_like']}
Humidity: {current['humidity']}
Current rain: {current['rain']}
Wind: {current['wind']}
Today's high: {today['high']}
Today's low: {today['low']}
Rain chance: {today['rain_chance']}
UV index: {today['uv']}

Return exactly these five short lines:
1. Summary: one sentence.
2. Travel: suitable / suitable with caution / avoid outdoor travel, with a short reason.
3. Clothing: one practical suggestion.
4. Best time: use forecast facts if possible; otherwise say check the hourly forecast.
5. Precaution: one important action.

Use simple English. Avoid greetings, repeated weather values,
long explanations, and invented facts.
"""

    completion = client.chat.completions.create(
        model=model,

        messages=[
            {
                "role": "system",
                "content": (
                    "You provide brief, practical weather travel guidance. "
                    "Never invent weather measurements or forecasts."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],

        max_completion_tokens=700,
        reasoning_effort="low"
    )

    answer = completion.choices[0].message.content

    if not answer or not answer.strip():
        raise RuntimeError(
            "Groq returned an empty travel advice response."
        )

    return answer.strip()


# ==========================================================
# CREATE REPORT
# ==========================================================

def create_report(client, model):

    print("\nFetching weather information...")

    weather_data = get_weather()

    initial_data = build_report_data(weather_data, "")

    print("Generating concise travel guidance...")

    advice = generate_travel_advice(
        client,
        model,
        initial_data
    )

    return build_report_data(weather_data, advice)


# ==========================================================
# PLAIN TEXT EMAIL
# ==========================================================

def create_plain_text(report):

    current = report["current"]
    today = report["today"]

    lines = [
        f"WEATHER BRIEFING - {report['location']}",
        f"Date: {report['generated_at']}",
        f"Coordinates: {report['coordinates']}",

        "",
        "CURRENT CONDITIONS",

        f"Condition: {current['condition']}",
        f"Temperature: {current['temperature']}",
        f"Feels like: {current['feels_like']}",
        f"Humidity: {current['humidity']}",
        f"Rain: {current['rain']}",
        f"Wind: {current['wind']}",
        f"Wind gusts: {current['gusts']}",
        f"Cloud cover: {current['cloud']}",
        f"Pressure: {current['pressure']}",

        "",
        "TODAY'S FORECAST",

        f"Condition: {today['condition']}",
        f"High / Low: {today['high']} / {today['low']}",
        f"Rain chance: {today['rain_chance']}",
        f"Expected rainfall: {today['rain_total']}",
        f"UV index: {today['uv']}",
        f"Maximum wind: {today['max_wind']}",
        f"Sunrise: {today['sunrise']}",
        f"Sunset: {today['sunset']}",

        "",
        "NEXT 12 HOURS",
        "Time | Condition | Temp | Rain chance | Rain | Wind | Visibility"
    ]

    for row in report["hourly"]:

        lines.append(
            f"{row['time']} | {row['condition']} | "
            f"{row['temperature']} | {row['rain_chance']} | "
            f"{row['rain']} | {row['wind']} | {row['visibility']}"
        )

    lines.extend([
        "",
        "TRAVEL GUIDANCE",
        report["travel_advice"],
        "",
        "Automatically generated weather briefing."
    ])

    return "\n".join(lines)


# ==========================================================
# HTML EMAIL
# ==========================================================

def create_html_email(report):

    current = report["current"]
    today = report["today"]

    def esc(value):
        return html.escape(str(value))

    current_cards = [
        ("Condition", current["condition"]),
        ("Temperature", current["temperature"]),
        ("Feels like", current["feels_like"]),
        ("Humidity", current["humidity"]),
        ("Rain", current["rain"]),
        ("Wind", current["wind"]),
        ("Wind gusts", current["gusts"]),
        ("Cloud cover", current["cloud"]),
        ("Pressure", current["pressure"])
    ]

    card_rows = []

    for start in range(0, len(current_cards), 3):

        row = current_cards[start:start + 3]

        cells = "".join(
            f"""
            <td style="width:33.33%;padding:12px;
                       border:1px solid #e8edf2;vertical-align:top;">
                <div style="font-size:12px;color:#687386;">
                    {esc(label)}
                </div>
                <div style="font-size:16px;font-weight:bold;
                            color:#172033;margin-top:5px;">
                    {esc(value)}
                </div>
            </td>
            """
            for label, value in row
        )

        if len(row) < 3:
            cells += (
                '<td style="width:33.33%;border:1px solid #e8edf2;"></td>'
                * (3 - len(row))
            )

        card_rows.append(f"<tr>{cells}</tr>")

    hourly_rows = ""

    for index, row in enumerate(report["hourly"]):

        background = "#ffffff" if index % 2 == 0 else "#f7f9fc"

        hourly_rows += f"""
        <tr style="background:{background};">
            <td>{esc(row['time'])}</td>
            <td>{esc(row['condition'])}</td>
            <td>{esc(row['temperature'])}</td>
            <td>{esc(row['rain_chance'])}</td>
            <td>{esc(row['rain'])}</td>
            <td>{esc(row['wind'])}</td>
            <td>{esc(row['visibility'])}</td>
        </tr>
        """

    if not hourly_rows:
        hourly_rows = (
            '<tr><td colspan="7">Hourly forecast is not available.</td></tr>'
        )

    today_items = [
        ("Condition", today["condition"]),
        ("High / Low", f"{today['high']} / {today['low']}"),
        ("Rain chance", today["rain_chance"]),
        ("Expected rainfall", today["rain_total"]),
        ("UV index", today["uv"]),
        ("Maximum wind", today["max_wind"]),
        ("Sunrise", today["sunrise"]),
        ("Sunset", today["sunset"])
    ]

    today_rows = ""

    for start in range(0, len(today_items), 2):

        left = today_items[start]

        right = (
            today_items[start + 1]
            if start + 1 < len(today_items)
            else ("", "")
        )

        today_rows += f"""
        <tr>
            <td style="padding:9px;border-bottom:1px solid #edf0f4;
                       color:#687386;">
                {esc(left[0])}
            </td>
            <td style="padding:9px;border-bottom:1px solid #edf0f4;
                       font-weight:bold;">
                {esc(left[1])}
            </td>
            <td style="padding:9px;border-bottom:1px solid #edf0f4;
                       color:#687386;">
                {esc(right[0])}
            </td>
            <td style="padding:9px;border-bottom:1px solid #edf0f4;
                       font-weight:bold;">
                {esc(right[1])}
            </td>
        </tr>
        """

    advice_html = "<br>".join(
        esc(line.strip())
        for line in report["travel_advice"].splitlines()
        if line.strip()
    )

    return f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0;padding:24px;background:#f2f5f8;
                 font-family:Arial,Helvetica,sans-serif;color:#172033;">

      <div style="max-width:720px;margin:0 auto;background:#ffffff;
                  border:1px solid #e5eaf0;border-radius:12px;
                  overflow:hidden;">

        <div style="background:#123b5d;padding:25px 28px;color:#ffffff;">

          <div style="font-size:12px;letter-spacing:1.5px;color:#c9d9e7;">
            DAILY WEATHER UPDATE
          </div>

          <h1 style="font-size:25px;margin:9px 0 5px;">
            Weather Briefing
          </h1>

          <div style="font-size:17px;">
            {esc(report['location'])}
          </div>

          <div style="font-size:12px;color:#d4e0e9;margin-top:9px;">
            {esc(report['generated_at'])}
          </div>

        </div>

        <div style="padding:24px 28px;">

          <h2 style="font-size:18px;margin:0 0 13px;color:#123b5d;">
            Current Conditions
          </h2>

          <table role="presentation"
                 style="width:100%;border-collapse:collapse;">
            {''.join(card_rows)}
          </table>

          <h2 style="font-size:18px;margin:26px 0 12px;color:#123b5d;">
            Today's Forecast
          </h2>

          <table role="presentation"
                 style="width:100%;border-collapse:collapse;font-size:13px;">
            {today_rows}
          </table>

          <h2 style="font-size:18px;margin:26px 0 12px;color:#123b5d;">
            Next 12 Hours
          </h2>

          <div style="overflow-x:auto;">

            <table style="width:100%;border-collapse:collapse;
                          font-size:12px;text-align:left;">

              <thead>
                <tr style="background:#eaf0f5;color:#34445a;">
                  <th style="padding:10px;">Time</th>
                  <th style="padding:10px;">Condition</th>
                  <th style="padding:10px;">Temp</th>
                  <th style="padding:10px;">Rain %</th>
                  <th style="padding:10px;">Rain</th>
                  <th style="padding:10px;">Wind</th>
                  <th style="padding:10px;">Visibility</th>
                </tr>
              </thead>

              <tbody>
                {hourly_rows}
              </tbody>

            </table>

          </div>

          <h2 style="font-size:18px;margin:26px 0 12px;color:#123b5d;">
            Travel Guidance
          </h2>

          <div style="background:#f4f8fb;border-left:4px solid #1685a5;
                      padding:15px 17px;border-radius:5px;
                      line-height:1.7;font-size:14px;">
            {advice_html}
          </div>

          <div style="margin-top:25px;padding-top:14px;
                      border-top:1px solid #e8edf2;
                      color:#7b8794;font-size:11px;line-height:1.6;">

            Coordinates: {esc(report['coordinates'])}<br>
            Forecast data provided by Open-Meteo.
            Automatically generated weather briefing.

          </div>

        </div>
      </div>

    </body>
    </html>
    """


# ==========================================================
# EMAIL SENDING
# ==========================================================

def send_email(recipient, report):

    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        raise RuntimeError("Gmail credentials are missing.")

    message = MIMEMultipart("alternative")

    message["Subject"] = (
        f"Weather Briefing | {LOCATION_NAME} | "
        f"{datetime.now(get_timezone()).strftime('%d %b %Y')}"
    )

    message["From"] = GMAIL_ADDRESS
    message["To"] = recipient

    plain_text = create_plain_text(report)
    html_content = create_html_email(report)

    message.attach(
        MIMEText(plain_text, "plain", "utf-8")
    )

    message.attach(
        MIMEText(html_content, "html", "utf-8")
    )

    with smtplib.SMTP(
        "smtp.gmail.com",
        587,
        timeout=30
    ) as server:

        server.starttls()

        server.login(
            GMAIL_ADDRESS,
            GMAIL_APP_PASSWORD
        )

        server.sendmail(
            GMAIL_ADDRESS,
            recipient,
            message.as_string()
        )

    print("\nEmail sent successfully!")


# ==========================================================
# GENERATE AND SEND REPORT
# ==========================================================

def run_weather_agent(client, model, recipient):

    try:

        print("\n===================================")
        print("GENERATING WEATHER REPORT")
        print("===================================")

        report = create_report(client, model)

        print("\nSending email...")

        send_email(recipient, report)

        logger.info("Weather briefing sent successfully.")

    except Exception as error:

        logger.exception(
            "Weather report generation failed: %s",
            error
        )


# ==========================================================
# DAILY SCHEDULER
# ==========================================================

def start_scheduler(client, model, recipient, schedule_time):

    timezone = get_timezone()

    print("\n===================================")
    print("DAILY WEATHER SCHEDULER STARTED")
    print("===================================")

    print(f"Location: {LOCATION_NAME}")
    print(f"Scheduled time: {schedule_time}")
    print(f"Timezone: {TIME_ZONE}")

    print("\nKeep this terminal open.")
    print("Press CTRL+C to stop the scheduler.")

    last_run_date = None

    while True:

        now = datetime.now(timezone)

        current_time = now.strftime("%H:%M")
        current_date = now.date()

        if (
            current_time == schedule_time
            and last_run_date != current_date
        ):

            logger.info("Scheduled weather briefing started.")

            run_weather_agent(
                client,
                model,
                recipient
            )

            last_run_date = current_date

        time.sleep(20)


# ==========================================================
# MAIN APPLICATION
# ==========================================================

def main():

    print("\n===================================")
    print("     WEATHER TRAVEL ASSISTANT")
    print("===================================")

    try:

        get_timezone()

        get_location()

        recipient = input(
            "\nEmail recipient address: "
        ).strip()

        if not recipient or "@" not in recipient:
            raise ValueError("Enter a valid recipient email address.")

        schedule_time = (
            input(
                "\nDaily report time in 24-hour format (HH:MM) [07:00]: "
            ).strip()
            or "07:00"
        )

        try:
            datetime.strptime(schedule_time, "%H:%M")
        except ValueError:
            raise ValueError(
                "Invalid time. Use HH:MM format, such as 07:00."
            )

        print("\nConnecting to Groq...")

        client, model = connect_groq()

        test_now = input(
            "\nSend a test report now? (y/n) [n]: "
        ).strip().lower()

        if test_now == "y":

            run_weather_agent(
                client,
                model,
                recipient
            )

        start_scheduler(
            client,
            model,
            recipient,
            schedule_time
        )

    except KeyboardInterrupt:

        print("\nWeather Assistant stopped.")

    except Exception as error:

        logger.exception(
            "Application could not start: %s",
            error
        )

        print("\nApplication setup error:", error)


# ==========================================================
# APPLICATION ENTRY POINT
# ==========================================================

if __name__ == "__main__":
    main()