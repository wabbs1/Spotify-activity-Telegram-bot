import traceback
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import keys
import time
import asyncio
from telegram import Bot
client_id=keys.client_id
client_secret=keys.client_secret
redirect_uri=keys.redirect_uri
bot = Bot(token=keys.telegram_bot_token)
async def send_to_telegram(message: str):
    await bot.send_message(chat_id=keys.chat_id, text=message)
sp1 = spotipy.Spotify(auth_manager=SpotifyOAuth(client_id=client_id,
                                               client_secret=client_secret,
                                               redirect_uri=redirect_uri,
                                               scope="user-read-currently-playing,user-read-playback-state",
                                               cache_path=".cache"))

sp2 = spotipy.Spotify(auth_manager=SpotifyOAuth(client_id=client_id,
                                               client_secret=client_secret,
                                               redirect_uri=redirect_uri,
                                               scope="user-read-currently-playing,user-read-playback-state",
                                               cache_path=".cache2"))




user_states={
    "User 1": {"url": None, "is_playing": None, "song_progress": None, "artists": [], "title": None},
    "User 2": {"url": None, "is_playing": None, "song_progress": None, "artists": [], "title": None}
}
async def output_playback_status(sp,label):
    state=user_states[label]
    results = sp.current_playback()
    if not results or "item" not in results:
        return  # No song playing
    
    #if url is blank, place the current playing song and populate the above values with those of that song.
    if not state["url"]:
        state["is_playing"]=results["is_playing"]
        state["song_progress"]=results["progress_ms"]
        state['artists'].clear()
        for artist in results["item"]["album"]['artists']:
            state['artists'].append(artist["name"])
        state["title"]=results["item"]["name"]
        state["url"]=results["item"]["external_urls"]["spotify"]
        if state["is_playing"]:
            #print (f"Now Listening To: {', '.join(artists)} - {title}")
            await send_to_telegram(f"{label} is Now Listening To: {', '.join(state['artists'])} - {state['title']}")
    
    #if url is not blank, compare url with the currently playing song
    #if its the same song then: 
    elif state["url"]==results["item"]["external_urls"]["spotify"]:
        #if url is the same, do nothing, but if the song_progress is less than 15 seconds post a message that the song is being replayed
        if results["progress_ms"]<state["song_progress"]:
            state["song_progress"]=results["progress_ms"]#update song progress for the same song
            if results["progress_ms"]<15000:
                if results["is_playing"]and state["is_playing"]: #if the song was playing before and is still playing now
                    #print(f"Replaying {', '.join(artists)} - {title}")
                    await send_to_telegram(f"{label} Replaying {', '.join(state['artists'])} - {state['title']}")
                elif not (results["is_playing"]) and state["is_playing"]: #if the song was playing earlier but now is paused
                    state["is_playing"]=results["is_playing"]
                    #print("paused")
                    await send_to_telegram(f"{label} paused")
                elif not(state["is_playing"]) and results["is_playing"]:#if the song was paused at first but now is playing
                    state["is_playing"]=results["is_playing"]
                    #print(f"resuming and replaying: {', '.join(artists)} - {title}")
                    await send_to_telegram(f"{label} resuming and replaying: {', '.join(state['artists'])} - {state['title']}")
            else:
                pass
        elif results["progress_ms"]>state["song_progress"]: #song progress is more than what it was at previous interval, usually means song is continuing play as expected
            state["song_progress"]=results["progress_ms"]#update song progress for the same song
            if results["is_playing"] and state["is_playing"]:#if the song was playing before and is still playing now
                pass
            elif not (results["is_playing"]) and state["is_playing"]:#if the song was playing earlier but now is paused
                state["is_playing"]=results["is_playing"]
                await send_to_telegram(f"{label} paused")
            elif not(state["is_playing"]) and results["is_playing"]:#if the song was paused at first but now is playing
                state["is_playing"]=results["is_playing"]
                await send_to_telegram(f"{label} resuming: {', '.join(state['artists'])} - {state['title']}")
    #if url is different state that a new song is playing.
    elif state["url"]!=results["item"]["external_urls"]["spotify"]:
        #update all the fields with details of the new song
        state["is_playing"]=results["is_playing"]
        state["song_progress"]=results["progress_ms"]
        state['artists'].clear()#clear artist list of previous song
        for artist in results["item"]["album"]['artists']:
            state['artists'].append(artist["name"])
        state["title"]=results["item"]["name"]
        state["url"]=results["item"]["external_urls"]["spotify"]

        if results["is_playing"]:#only display message if the play state is true
            await send_to_telegram(f"{label} is Now Listening To: {', '.join(state['artists'])} - {state['title']}")

async def main_loop():
    while True:
        try:
            await output_playback_status(sp1,"User 1")
            await output_playback_status(sp2,"User 2")
        except Exception as e:
            print("Error in main loop:", e)
            traceback.print_exc()
        await asyncio.sleep(10)

# Run the async main loop
asyncio.run(main_loop())