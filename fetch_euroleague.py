import json
import datetime
import urllib.request
import xml.etree.ElementTree as ET

SEASON = "E2026"
HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_text(url):
    print(f"Fetching: {url}")
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8")

def get_standings():
    try:
        xml_text = fetch_text(f"https://api-live.euroleague.net/v1/standings?seasonCode={SEASON}")
        root = ET.fromstring(xml_text)
        standings = []
        for idx, team in enumerate(root.findall(".//team"), start=1):
            code = (team.findtext("code") or "").strip()
            name = (team.findtext("name") or "Unknown").strip()
            wins = int(team.findtext("wins") or 0)
            losses = int(team.findtext("losses") or 0)
            pos = int(team.findtext("ranking") or idx)
            standings.append({
                "pos": pos,
                "team": name,
                "code": code,
                "w": wins,
                "l": losses,
            })
        if standings:
            return sorted(standings, key=lambda x: x["pos"])
    except Exception as e:
        print(f"v1 standings fallback failed: {e}")

    rounds_data = json.loads(fetch_text(f"https://api-live.euroleague.net/v2/competitions/E/seasons/{SEASON}/rounds"))
    rounds = rounds_data.get("data", rounds_data if isinstance(rounds_data, list) else [])
    latest_round = max((r.get("round", 1) for r in rounds), default=1)
    data = json.loads(fetch_text(f"https://api-live.euroleague.net/v2/competitions/E/seasons/{SEASON}/rounds/{latest_round}/standings"))
    items = data if isinstance(data, list) else data.get("standings", data.get("data", []))
    standings = []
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
    data = json.loads(fetch_text(f"https://api-live.euroleague.net/v2/competitions/E/seasons/{SEASON}/games?teamCode={team_code}"))
    games = data.get("data", data if isinstance(data, list) else [])
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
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
            "sort_key": date_str,
            "round": f"R{g.get('round', '?')}",
            "date": nice_date,
            "opponent": f"{opp_name} ({venue_tag})"
        })
    # Sort chronologically so the very next game comes first
    upcoming.sort(key=lambda x: x["sort_key"])
    return [{k: v for k, v in item.items() if k != "sort_key"} for item in upcoming[:5]]

def main():
    payload = {
        "updated": "Updated " + datetime.datetime.now(datetime.timezone.utc).strftime("%d %b %Y %H:%M UTC"),
        "standings": get_standings(),
        "olympiacos_next5": get_next_five("OLY"),
        "panathinaikos_next5": get_next_five("PAN"),
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print("data.json updated successfully!")

if __name__ == "__main__":
    main()
