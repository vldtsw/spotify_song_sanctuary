"""
Script to backup liked songs from Spotify to a local JSON file.
"""

import json
import os
import sys
from datetime import date

import questionary
from spotipy import SpotifyOAuth, Spotify

CREDENTIALS_FILE = 'credentials.json'
TRACKS_PER_REQUEST = 50
SCOPE = 'user-library-read'


def load_credentials() -> dict[str, str]:
    try:
        with open(CREDENTIALS_FILE, encoding='utf-8') as file:
            credentials = json.load(file)
    except FileNotFoundError:
        return prompt_credentials()
    os.chmod(CREDENTIALS_FILE, 0o600)
    return credentials


def prompt_credentials() -> dict[str, str]:
    credentials = {
        'client_id': questionary.text('Enter your Spotify client ID:').unsafe_ask(),
        'client_secret': questionary.password('Enter your Spotify client secret:').unsafe_ask(),
        'redirect_uri': questionary.text('Enter your Spotify redirect URI:').unsafe_ask(),
    }
    credentials = {key: value.strip() for key, value in credentials.items()}
    fd = os.open(CREDENTIALS_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as file:
        json.dump(credentials, file)
    return credentials


def authenticate_spotify(credentials: dict[str, str]) -> Spotify:
    auth_manager = SpotifyOAuth(
        client_id=credentials['client_id'],
        client_secret=credentials['client_secret'],
        redirect_uri=credentials['redirect_uri'],
        scope=SCOPE,
    )
    return Spotify(auth_manager=auth_manager)


def backup_liked_songs(spotify: Spotify) -> None:
    track_backup = []
    page = spotify.current_user_saved_tracks(limit=TRACKS_PER_REQUEST)

    while page:
        for item in page['items']:
            # The market lists (about 185 country codes each) are most of the file size.
            item['track'].pop('available_markets', None)
            item['track']['album'].pop('available_markets', None)
        track_backup.extend(page['items'])
        print(f"\rFetched {len(track_backup)}/{page['total']} songs", end='', flush=True)
        page = spotify.next(page)
    print()

    file_name = f"spotify_backup_{date.today()}.json"
    with open(file_name, 'w', encoding='utf-8') as file:
        json.dump(track_backup, file, ensure_ascii=False, separators=(',', ':'))

    print(f'Backup of {len(track_backup)} songs saved to {file_name}')


def main():
    try:
        credentials = load_credentials()
    except KeyboardInterrupt:
        sys.exit('\nCancelled.')
    spotify = authenticate_spotify(credentials=credentials)
    backup_liked_songs(spotify=spotify)


if __name__ == '__main__':
    main()
