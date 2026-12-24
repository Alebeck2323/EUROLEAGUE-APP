import json
import datetime
import urllib.request

SEASON = "E2026"
BASE_URL = "https://api-live.euroleague.net/v2/competitions/E/seasons"

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def get_standings():
    url = f"{BASE_URL}/{SEASON}/standings"
    data = fetch_json(url)
    standings = []
    # API may return list or dict with 'standings'
    items = data if isinstance(data, list) else data.get("standings", data.get("data", []))
    for row in items:
        club = row.get("club", {})
        standings.append({
            "pos": row.get("position", len(standings) + 1),
            "team": club.get("name", row.get("team", "Unknown")),
            "code": club.get("code", ""),
            "w": row.get("gamesWon", row.get("w", 0)),
            "l": row.get("gamesLost", row.get("l", 0)),
        })
    return standings

def get_next_five(team_code):
    url = f"{BASE_URL}/{SEASON}/games?teamCode={team_code}"
    data = fetch_json(url)
    games = data.get("data", data if isinstance(data, list) else [])
    now = datetime.datetime.utcnow().isoformat()
    upcoming = []
    for g in games:
        date_str = g.get("date", "")
        if g.get("played") or (date_str and date_str < now):
            continue
        local = g.get("local", {}).get("club", {})
        road = g.get("road", {}).get("club", {})
        is_home = local.get("code") == team_code
        opp_name = road.get("name") if is_home else local.get("name")
        venue_tag = "Home" if is_home else "Away"
        try:
            dt = datetime.datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            nice_date = dt.strftime("%a %d %b")
        except Exception:
            nice_date = date_str[:10]
        upcoming.append({
            "round": f"R{g.get('round', '?')}",
            "date": nice_date,
            "opponent": f"{opp_name} ({venue_tag})"
        })
    return upcoming[:5]

def main():
    payload = {
        "updated": "Updated " + datetime.datetime.utcnow().strftime("%d %b %Y %H:%M UTC"),
        "standings": get_standings(),
        "olympiacos_next5": get_next_five("OLY"),
        "panathinaikos_next5": get_next_five("PAO"),
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print("data.json updated successfully!")

if __name__ == "__main__":
    main()
