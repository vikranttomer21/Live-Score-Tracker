import time
import threading
import atexit
import traceback
from flask import Flask, jsonify, render_template, request
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from urllib.parse import quote, unquote

# --- CONFIGURATION ---
BASE_URL = "https://crex.com"
MATCH_LIST_REFRESH_INTERVAL = 120
MATCH_DATA_CACHE_DURATION = 4

app = Flask(__name__)

# --- Caching and Global Driver ---
matches_cache = {}
match_data_cache = {}
cache_lock = threading.Lock()
DRIVER = None

def initialize_driver():
    """Initializes and returns a single, persistent Selenium WebDriver."""
    global DRIVER
    if DRIVER:
        return
    print("--- INITIALIZING NEW SELENIUM DRIVER ---")
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--log-level=3')
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    try:
        DRIVER = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        print("--- SELENIUM DRIVER INITIALIZED SUCCESSFULLY ---")
    except Exception as e:
        print(f"!!! FAILED TO INITIALIZE DRIVER: {e}")
        DRIVER = None

def close_driver():
    """Closes the driver properly when the application exits."""
    global DRIVER
    if DRIVER:
        print("--- CLOSING SELENIUM DRIVER ---")
        DRIVER.quit()
        DRIVER = None

atexit.register(close_driver)

def get_live_matches_list():
    """Scrapes the homepage to get a list of all live matches."""
    global matches_cache
    print("Refreshing live match list from CREX...")
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--log-level=3')
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    matches = []
    try:
        driver.get(BASE_URL)
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='/scoreboard/']")))
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        
        for card in soup.select("a[href*='/scoreboard/']"):
            if not card.select_one(".live-bar"): 
                continue

            match_url = card.get('href')
            teams = card.select(".team-name")
            scores = card.select(".runs")
            status = card.select_one(".final-result")

            if len(teams) >= 2:
                matches.append({
                    "team1": teams[0].text.strip(), "team2": teams[1].text.strip(),
                    "score1": scores[0].text.strip() if scores else "",
                    "score2": scores[1].text.strip() if len(scores) > 1 else "",
                    "status": status.text.strip() if status else "Live",
                    "url": quote(match_url.lstrip('/'), safe='')
                })
    except Exception as e:
        print(f"Error fetching match list: {e}")
        traceback.print_exc()
    finally:
        driver.quit()
    with cache_lock:
        matches_cache = {'timestamp': time.time(), 'data': matches}
    print(f"Found {len(matches)} live matches.")


def update_match_list_periodically():
    while True:
        get_live_matches_list()
        time.sleep(MATCH_LIST_REFRESH_INTERVAL)

def scrape_single_match_data(match_url):
    """
    Scrapes data from Live, Info, and Scorecard tabs for a single match.
    """
    global DRIVER
    if not DRIVER:
        initialize_driver()
        if not DRIVER:
            return {"error": "Selenium driver could not be initialized."}

    cache_entry = match_data_cache.get(match_url)
    if cache_entry and time.time() - cache_entry.get('timestamp', 0) < MATCH_DATA_CACHE_DURATION:
        return cache_entry['data']
        
    print(f"--- Scraping fresh data for all tabs: {match_url} ---")
    
    current_data = {}
    try:
        # Load the initial (Live) page
        full_url = f"{BASE_URL}/{match_url}"
        DRIVER.get(full_url)
        WebDriverWait(DRIVER, 20).until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.live-score-card")))
        soup_live = BeautifulSoup(DRIVER.page_source, 'html.parser')

        # --- SCRAPE LIVE TAB DATA ---
        team1_name_el = soup_live.select_one("div.team-name.team-1")
        team_score_container = soup_live.select_one("div.runs.f-runs")
        score = team_score_container.select_one("span:nth-of-type(1)").text.strip() if team_score_container else "0-0"
        overs = f'({team_score_container.select_one("span:nth-of-type(2)").text.strip()})' if team_score_container else "(0.0)"
        crr_el = soup_live.select_one("div.team-run-rate span.data")
        live_event_el = soup_live.select_one("div.result-box")
        toss_info_el = soup_live.select_one(".final-result.m-none")

        current_data.update({
            'team1_name': team1_name_el.text.strip() if team1_name_el else "Team 1", 
            'team1_score': score, 'overs': overs, 'crr': crr_el.text.strip() if crr_el else "-.--", 
            'live_event': live_event_el.text.strip() if live_event_el else 'Live',
            'toss_info': toss_info_el.text.strip() if toss_info_el else 'Toss not updated'
        })
        
        batsmen_cards, bowler_card = [], None
        for card in soup_live.select('.batsmen-partnership'):
            if card.select_one('.bowler'): bowler_card = card
            else: batsmen_cards.append(card)
        
        if len(batsmen_cards) > 0:
            b1_name_el = batsmen_cards[0].select_one(".batsmen-name p")
            b1_score_els = batsmen_cards[0].select(".batsmen-score p")
            current_data['batsman1_name'] = b1_name_el.text.strip() if b1_name_el else "Batsman 1"
            if len(b1_score_els) == 2:
                current_data['batsman1_score'] = f'{b1_score_els[0].text.strip()} ({b1_score_els[1].text.strip()})'

        if len(batsmen_cards) > 1:
            b2_name_el = batsmen_cards[1].select_one(".batsmen-name p")
            b2_score_els = batsmen_cards[1].select(".batsmen-score p")
            current_data['batsman2_name'] = b2_name_el.text.strip() if b2_name_el else "Batsman 2"
            if len(b2_score_els) == 2:
                current_data['batsman2_score'] = f'{b2_score_els[0].text.strip()} ({b2_score_els[1].text.strip()})'
        
        if bowler_card:
            bowler_name_el = bowler_card.select_one(".batsmen-name p")
            bowler_score_els = bowler_card.select(".batsmen-score.bowler p")
            current_data['bowler_name'] = bowler_name_el.text.strip() if bowler_name_el else "Bowler"
            if len(bowler_score_els) == 2:
                current_data['bowler_figures'] = f'{bowler_score_els[0].text.strip()} ({bowler_score_els[1].text.strip()})'

        commentary_feed = []
        for item in soup_live.select("div.cm-b-roundcard"):
            over_el, commentary_el = item.select_one('.cm-b-over'), item.select_one('.cm-b-comment-c1')
            if over_el and commentary_el:
                commentary_feed.append({"text": f"({over_el.text.strip()}) {commentary_el.text.strip()}"})
        current_data['commentary_feed'] = commentary_feed

        # --- CLICK AND SCRAPE 'INFO' TAB ---
        DRIVER.find_element(By.CSS_SELECTOR, "a[href*='/info']").click()
        WebDriverWait(DRIVER, 10).until(EC.visibility_of_element_located((By.CSS_SELECTOR, "app-match-info")))
        soup_info = BeautifulSoup(DRIVER.page_source, 'html.parser')
        
        current_data['match_info_details'] = {
            "series": soup_info.select_one("div.s-name").text.strip() if soup_info.select_one("div.s-name") else "N/A",
            "date": soup_info.select_one("div.match-date > div").text.strip() if soup_info.select_one("div.match-date > div") else "N/A",
            "venue": "N/A"
        }

        xi_data = {"team1_name": "Team 1", "team1": [], "team2_name": "Team 2", "team2": []}
        xi_buttons = DRIVER.find_elements(By.CSS_SELECTOR, "button.playingxi-button")
        if len(xi_buttons) >= 2:
            xi_data["team1_name"] = xi_buttons[0].text.strip()
            soup_info_t1 = BeautifulSoup(DRIVER.page_source, 'html.parser')
            for row in soup_info_t1.select(".playingxi-card-row"):
                name, role = row.select_one(".p-name"), row.select_one(".bat-ball-type > div")
                if name and role:
                    xi_data["team1"].append({"name": name.text.strip(), "role": role.text.strip()})

            xi_data["team2_name"] = xi_buttons[1].text.strip()
            xi_buttons[1].click()
            time.sleep(0.5)
            soup_info_t2 = BeautifulSoup(DRIVER.page_source, 'html.parser')
            for row in soup_info_t2.select(".playingxi-card-row"):
                name, role = row.select_one(".p-name"), row.select_one(".bat-ball-type > div")
                if name and role:
                    xi_data["team2"].append({"name": name.text.strip(), "role": role.text.strip()})
        current_data['playing_xi'] = xi_data


        # --- CLICK AND SCRAPE 'SCORECARD' TAB ---
        DRIVER.find_element(By.CSS_SELECTOR, "a[href*='/scorecard']").click()
        WebDriverWait(DRIVER, 10).until(EC.visibility_of_element_located((By.CSS_SELECTOR, "app-scorecard-table")))
        soup_scorecard = BeautifulSoup(DRIVER.page_source, 'html.parser')
        
        scorecard_tables = soup_scorecard.select("app-scorecard-table")
        if len(scorecard_tables) > 0:
            batting_data = []
            for row in scorecard_tables[0].select("tbody tr"):
                cols = row.select("td")
                if len(cols) >= 6:
                    batting_data.append({
                        "name": cols[0].select_one(".player-name").text.strip(),
                        "dismissal": cols[0].select_one(".decision").text.strip(),
                        "R": cols[1].text.strip(), "B": cols[2].text.strip(),
                        "4s": cols[3].text.strip(), "6s": cols[4].text.strip(),
                        "SR": cols[5].text.strip()
                    })
            current_data['batting_scorecard'] = batting_data

        if len(scorecard_tables) > 1:
            bowling_data = []
            for row in scorecard_tables[1].select("tbody tr"):
                cols = row.select("td")
                if len(cols) >= 6:
                    bowling_data.append({
                        "name": cols[0].select_one(".player-name").text.strip(),
                        "O": cols[1].text.strip(), "M": cols[2].text.strip(),
                        "R": cols[3].text.strip(), "W": cols[4].text.strip(),
                        "ER": cols[5].text.strip()
                    })
            current_data['bowling_scorecard'] = bowling_data

        with cache_lock:
            match_data_cache[match_url] = {'timestamp': time.time(), 'data': current_data}
        return current_data

    except Exception as e:
        print(f"An error occurred while scraping {match_url}: {e}")
        traceback.print_exc()
        close_driver()
        return {"error": "An error occurred during scraping. The scraper will restart."}

# --- Flask Routes ---
@app.route('/')
def home():
    with cache_lock:
        match_list = matches_cache.get('data', [])
    return render_template('matches.html', matches=match_list)

@app.route('/match')
def match_view():
    return render_template('index.html', match_url_encoded=request.args.get('url'))

@app.route('/scorecard')
def scorecard_view():
    return render_template('scorecard.html', match_url_encoded=request.args.get('url'))

@app.route('/info')
def info_view():
    return render_template('match_info.html', match_url_encoded=request.args.get('url'))

@app.route('/api/matches')
def api_matches():
    with cache_lock:
        return jsonify(matches_cache.get('data', []))

@app.route('/api/score')
def api_score():
    match_url_encoded = request.args.get('url')
    if not match_url_encoded:
        return jsonify({"error": "No match URL provided"}), 400
    data = scrape_single_match_data(unquote(match_url_encoded))
    return jsonify(data)

if __name__ == "__main__":
    initialize_driver()
    match_list_thread = threading.Thread(target=update_match_list_periodically, daemon=True)
    match_list_thread.start()
    app.run(debug=True, use_reloader=False)