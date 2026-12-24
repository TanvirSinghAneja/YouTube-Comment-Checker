import re
from googleapiclient.discovery import build
# ---------------- CONFIGURATION ----------------
API_KEY = "PASTE_YOUR_KEY"
CHANNEL_ID = "UCCgS_0yaZqsHj2dLCc34ETA"
TARGET_PHRASES = [
    "charlie chaplin",
    "classic comedy",
    "words",
    "without laughing ",
    "legend"
]
youtube = build("youtube", "v3", developerKey=API_KEY)
# ---------------- GET UPLOADS PLAYLIST ----------------
def get_uploads_playlist_id(channel_id):
    request = youtube.channels().list(
        part="contentDetails",
        id=channel_id)
    response = request.execute()
    return response["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
# ---------------- GET ALL VIDEO IDS ----------------
def get_all_video_ids(playlist_id):
    video_ids = []
    next_page_token = None
    while True:
        request = youtube.playlistItems().list(
            part="contentDetails",
            playlistId=playlist_id,
            maxResults=50,
            pageToken=next_page_token)
        response = request.execute()
        for item in response["items"]:
            video_ids.append(item["contentDetails"]["videoId"])
        next_page_token = response.get("nextPageToken")
        if not next_page_token:
            break
    return video_ids
# ---------------- GET VIDEO COMMENTS ----------------
def get_video_comments(video_id):
    comments = []
    next_page_token = None
    while True:
        try:
            request = youtube.commentThreads().list(
                part="snippet,replies",
                videoId=video_id,
                maxResults=100,
                textFormat="plainText",
                pageToken=next_page_token)
            response = request.execute()
            for item in response["items"]:
                top_comment = item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
                comments.append(top_comment)
                if "replies" in item:
                    for reply in item["replies"]["comments"]:
                        comments.append(reply["snippet"]["textDisplay"])
            next_page_token = response.get("nextPageToken")
            if not next_page_token:
                break
        except Exception as e:
            print(f"Skipping video {video_id}: {e}")
            break
    return comments
# ---------------- ANALYZE CHANNEL ----------------
def analyze_channel():
    print("Fetching channel uploads playlist...")
    uploads_id = get_uploads_playlist_id(CHANNEL_ID)
    video_ids = get_all_video_ids(uploads_id)
    print(f"Found {len(video_ids)} videos. Scanning comments...")
    # Prepare search patterns once
    patterns = {phrase: re.compile(
            r"\b" + re.escape(phrase.strip()) + r"\b",
            re.IGNORECASE)
        for phrase in TARGET_PHRASES}
    # Initialize counters
    phrase_occurrences = {phrase: 0 for phrase in TARGET_PHRASES}
    phrase_comments = {phrase: 0 for phrase in TARGET_PHRASES}
    unique_matching_comments = 0
    total_comments_scanned = 0
    # Scan videos
    for idx, video_id in enumerate(video_ids, 1):
        comments = get_video_comments(video_id)
        total_comments_scanned += len(comments)
        # Scan comments
        for comment in comments:
            matched_this_comment = False
            for phrase, pattern in patterns.items():
                matches = pattern.findall(comment)
                if matches:
                    phrase_occurrences[phrase] += len(matches)
                    phrase_comments[phrase] += 1
                    matched_this_comment = True
            if matched_this_comment:
                unique_matching_comments += 1
        # Show progress
        if idx % 10 == 0:
            print(f"Processed {idx}/{len(video_ids)} videos...")
    # Display results
    print("\n--- RESULTS ---")
    print(f"Total comments scanned: {total_comments_scanned:,}")
    print("\n--- PHRASE BREAKDOWN ---")
    for phrase in TARGET_PHRASES:
        print(f"\n{phrase.strip()}:")
        print(f"  Total occurrences: {phrase_occurrences[phrase]:,}")
        print(f"  Comments containing phrase: {phrase_comments[phrase]:,}")
    print(f"\nUnique matching comments: {unique_matching_comments:,}")
# ---------------- RUN PROGRAM ----------------
if __name__ == "__main__":
    analyze_channel()
