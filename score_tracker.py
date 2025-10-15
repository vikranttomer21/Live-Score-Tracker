import time
import os
from bs4 import BeautifulSoup

# --- Selenium Imports ---
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- CONFIGURATION for CREX ---
# IMPORTANT: You MUST replace this with the URL of a LIVE match!
MATCH_URL = "https://crex.com/scoreboard/V6R/1UW/2nd-Match/1H/1I/aus-w-vs-nz-w-2nd-match-womens-world-cup-2025/live"

# --- NEW SELECTORS for a LIVE CREX Match ---
TEAM_1_NAME_SELECTOR = "div.team-1"
TEAM_1_SCORE_SELECTOR = "div.team-inning .team-score"
TEAM_2_NAME_SELECTOR = "div.team-2"

# <-- New, more detailed commentary selectors -->
OVER_SELECTOR = "span.cm-b-over"
BALL_RESULT_SELECTOR = "span.cm-b-ballupdate"
COMMENTARY_TEXT_SELECTOR = "span.cm-b-comment-c1"

def get_live_score_from_crex():
    """
    Uses Selenium to scrape detailed live score and commentary from CREX.
    """
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
    
    try:
        driver.get(MATCH_URL)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.live-score-card"))
        )
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')

        # Scrape team info
        team1_name_el = soup.select_one(TEAM_1_NAME_SELECTOR)
        team1_score_el = soup.select_one(TEAM_1_SCORE_SELECTOR)
        team2_name_el = soup.select_one(TEAM_2_NAME_SELECTOR)
        
        # <-- Scrape detailed commentary elements -->
        over_el = soup.select_one(OVER_SELECTOR)
        ball_result_el = soup.select_one(BALL_RESULT_SELECTOR)
        commentary_text_el = soup.select_one(COMMENTARY_TEXT_SELECTOR)

        # Convert team info to text
        team1_name = team1_name_el.text.strip() if team1_name_el else "Team 1 N/A"
        team1_score = team1_score_el.text.strip().replace("\n", "") if team1_score_el else "0-0 (0.0)"
        team2_name = team2_name_el.text.strip() if team2_name_el else "Team 2 N/A"

        # <-- Combine commentary details into one string -->
        over = over_el.text.strip() if over_el else ""
        ball_result = ball_result_el.text.strip() if ball_result_el else ""
        commentary_text = commentary_text_el.text.strip() if commentary_text_el else "Waiting for update..."
        
        # Create a detailed update string, e.g., "(2.6) S Soni to A Sudha, 4 runs"
        full_update = f"({over}) {commentary_text}, {ball_result} runs" if over and ball_result else commentary_text

        return {
            "team1": team1_name, "score1": team1_score,
            "team2": team2_name,
            "update": full_update # <-- The new, more detailed update
        }
    except Exception as e:
        return {"error": f"An error occurred. Check URL or selectors. Details: {e}"}
    finally:
        driver.quit()

def display_live_score(score_data):
    """Clears the screen and displays the live score and detailed updates."""
    os.system('cls' if os.name == 'nt' else 'clear')
    print("========================================")
    print("    🔴 LIVE CRICKET TRACKER")
    print("========================================")

    if "error" in score_data:
        print(f"\nERROR: {score_data['error']}\n")
    else:
        print(f"\n{score_data['team1']:<15} | {score_data['score1']}")
        print(f"{score_data['team2']:<15} | (Yet to Bat)")
        print("-" * 40)
        print(f"Update: {score_data['update']}")
        print("-" * 40)
    
# --- Main Execution Loop ---
if __name__ == "__main__":
    while True:
        score = get_live_score_from_crex()
        display_live_score(score)
        
        print(f"\nRefreshing in 10 seconds... (Press Ctrl+C to stop)")
        time.sleep(10)