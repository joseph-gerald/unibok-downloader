import os
import json
import re
from colorama import Fore, Style
import requests
import httpx

def sanitize_filename(filename):
    """Removes illegal characters for filenames."""
    return re.sub(r'[\\/*?:"<>|]', "", filename)

def download_book(entry, client, session_id):
    """Handles the downloading process for a single book entry."""
    url = entry.download_url
    clean_title = sanitize_filename(entry.title)
    filename = f"dl/{clean_title}.epub"
    
    print(f"\n{Fore.CYAN}Starting download:{Style.RESET_ALL} {entry.title}")
    
    try:
        with client.stream("GET", url) as r:
            r.raise_for_status()
            total = int(r.headers.get("Content-Length") or 0)
            downloaded = 0
            with open(filename, "wb") as f:
                for chunk in r.iter_bytes():
                    if not chunk:
                        continue
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total:
                        pct = downloaded * 100 / total
                        print(f"\r{Fore.CYAN}Progress:{Style.RESET_ALL} {downloaded}/{total} bytes ({pct:.1f}%)", end="", flush=True)
                    else:
                        print(f"\r{Fore.CYAN}Progress:{Style.RESET_ALL} {downloaded} bytes", end="", flush=True)
            print(f"\n{Fore.GREEN}Done! Saved to {filename}{Style.RESET_ALL}")
    except Exception as e:
        print(f"\n{Fore.RED}Failed to download {entry.title}: {e}{Style.RESET_ALL}")

print(f"{Fore.CYAN}Fetching available books...{Style.RESET_ALL}")

session_id = input("Your Session ID: ")
session = requests.Session()
session.cookies.set("connect.sid", session_id, domain="les.unibok.no")

res = session.get("https://les.unibok.no/get-shelf?debug=0")
data = res.json()
raw_entries = data["result"]

class Entry:
    def __init__(self, raw):
        self.id = raw["id"]
        self.productid = raw["productid"]
        self.title = raw["title"]
        self.publisherid = raw["publisherid"]
        self.epubid = raw["epubid"]
        self.download_url = f"https://les.unibok.no/bookresource/publisher/{self.publisherid}/book/{self.productid}/epub/{self.epubid}/offline.ub"

entries = [Entry(entry) for entry in raw_entries]

print()
print(f"{Fore.CYAN}Available Books:{Style.RESET_ALL}")
print(f"{Fore.LIGHTBLACK_EX}[{Style.RESET_ALL}{Fore.YELLOW} 0 {Style.RESET_ALL}{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} {Fore.YELLOW}DOWNLOAD ALL BOOKS{Style.RESET_ALL}")

for i, entry in enumerate(entries):
    index_str = str(i + 1).zfill(3)
    print(f"{Fore.LIGHTBLACK_EX}[{Style.RESET_ALL}{Fore.GREEN}{index_str}{Style.RESET_ALL}{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL} {entry.title}")

selected_entries = []

while True:
    try:
        print()
        choice = input("Select book number (or 0 for ALL): ").strip()
        selected_index = int(choice)
        
        if selected_index == 0:
            selected_entries = entries
            print(f"{Fore.YELLOW}Selected all {len(entries)} books.{Style.RESET_ALL}")
            break
        elif 1 <= selected_index <= len(entries):
            selected_entries = [entries[selected_index - 1]]
            print(f"{Fore.CYAN}Selected:{Style.RESET_ALL} {selected_entries[0].title}")
            break
        else:
            raise ValueError("Index out of range")
    except ValueError:
        print(f"{Fore.RED}Invalid input. Please enter a number from the list.{Style.RESET_ALL}")

os.makedirs("dl", exist_ok=True)

# Use a single client for efficiency
with httpx.Client(timeout=None) as client:
    client.cookies.set("connect.sid", session_id, domain="les.unibok.no")
    for entry in selected_entries:
        download_book(entry, client, session_id)

print(f"\n{Fore.GREEN}Task finished!{Style.RESET_ALL}")