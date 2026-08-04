import os
import time
from shutil import which
import streamlit as st
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.options import Options

# --- 1. INITIALIZATION ---
# Safely load local environment variables if dotenv is installed (ignores in Cloud)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

def wait_for_page_to_load(driver, wait):
    try:
        wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
    except Exception:
        pass

def scrape_profile(profile_url):
    # --- 2. CREDENTIAL MANAGEMENT ---
    email = os.environ.get("LINKEDIN_EMAIL")
    password = os.environ.get("LINKEDIN_PASSWORD")

    if not email or not password:
        try:
            email = st.secrets["LINKEDIN_EMAIL"]
            password = st.secrets["LINKEDIN_PASSWORD"]
        except Exception:
            pass

    if not email or not password:
        return None, None, None, "Credentials missing. Please set environment variables or secrets."

    # --- 3. BROWSER CONFIGURATION ---
    chrome_options = Options()
    
    # Route to Streamlit Cloud's Chromium binary if it exists
    chromium_path = which("chromium")
    if chromium_path:
        chrome_options.binary_location = chromium_path
        
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36")

    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 15)
    driver.maximize_window()

    try:
        # --- 4. LOGIN SEQUENCE ---
        driver.get("https://www.linkedin.com/login")
        wait_for_page_to_load(driver, wait)
        time.sleep(3)

        email_inputs = driver.find_elements(By.XPATH, "//input[contains(@autocomplete, 'username') or @type='email' or @type='text']")
        for field in email_inputs:
            if field.is_displayed():
                field.clear()
                field.send_keys(email)
                break

        password_inputs = driver.find_elements(By.XPATH, "//input[contains(@autocomplete, 'current-password') or @type='password']")
        for field in password_inputs:
            if field.is_displayed():
                field.clear()
                field.send_keys(password)
                field.send_keys(Keys.RETURN)
                break

        wait_for_page_to_load(driver, wait)
        time.sleep(6)

        # --- 5. NAVIGATION & RENDERING ---
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[-1])

        driver.get(profile_url)
        wait_for_page_to_load(driver, wait)
        time.sleep(3)

        for i in range(1, 5):
            driver.execute_script(f"window.scrollTo(0, {i * 400});")
            time.sleep(1)

        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(2)

        # --- 6. DATA EXTRACTION ---
        
        # Open to Work
        open_to_work_data = "No 'Open to Work' section found."
        try:
            otw_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'Open to work') or contains(text(), 'is Open to Work')]/ancestor::div[contains(@class, 'ph5') or contains(@class, 'pv')] | //a[contains(., 'Show details')]/ancestor::div[1]")
            for el in otw_elements:
                text = el.text.strip()
                if "Show details" in text or "Open to work" in text:
                    open_to_work_data = text
                    break
        except Exception:
            pass

        # Heading
        heading_data = "Heading not found."
        try:
            heading_elements = driver.find_elements(By.XPATH, "//main//section[1]//div[contains(@class, 'text-body-medium')] | //main//section[1]//p")
            for el in heading_elements:
                text = el.text.strip()
                if len(text) > 15 and "connections" not in text.lower():
                    heading_data = text
                    break
        except Exception:
            pass

        # About
        about_data = "About section not found."
        try:
            about_container = driver.find_elements(By.XPATH, "//div[@id='about']/parent::section | //h2[contains(., 'About')]/ancestor::section[1]")
            if about_container:
                raw_about = about_container[0].text.strip()
                about_start_index = raw_about.rfind("About\n")
                if about_start_index != -1:
                    raw_about = raw_about[about_start_index + 6:].strip()
                about_data = raw_about
        except Exception:
            pass

        return open_to_work_data, heading_data, about_data, None

    except Exception as e:
        return None, None, None, f"Scraping failed: {str(e)}"
    finally:
        # --- 7. CLEANUP ---
        driver.quit()

# --- 8. STREAMLIT UI ---
st.set_page_config(page_title="LinkedIn Profile Scraper", layout="centered")
st.title("LinkedIn Profile Scraper")

url_input = st.text_input("Enter LinkedIn Profile URL:")

if st.button("Scrape Profile"):
    if url_input:
        with st.spinner("Scraping in progress (this takes about 25-30 seconds due to anti-bot measures)..."):
            otw, heading, about, error = scrape_profile(url_input)

            if error:
                st.error(error)
            else:
                st.success("Extraction Complete!")
                
                st.subheader("Open to Work")
                st.text(otw)
                
                st.subheader("Heading")
                st.text(heading)
                
                st.subheader("About")
                st.text(about)
    else:
        st.warning("Please enter a valid LinkedIn URL.")