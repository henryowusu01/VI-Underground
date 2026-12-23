from pathlib import Path
import math
import random
import asyncio
import flet as ft
import flet_audio as fta
from core.scanner import Track, format_duration, scan_music_folder

BG_DARK = "#0A0A0F" #BACKGROUND COLOR
BG_CARD = "#13131C" #CARD COLOR
BG_ROW = "#191926" #ROW COLOR
PRIMARY = "#FF1744" #PRIMARY COLOR
SECONDARY = "#40F9FF" #SECONDARY COLOR
BORDER_SUBTLE = "#262638" #SUBTLE BORDER COLOR
TEXT_DIM = "#8E8EA0" #DIM TEXT COLOR

# These aliases match the names used by the visualizer and player controls.
CYAN = SECONDARY
CRIMSON = PRIMARY

NUM_BARS = 28 #tHIS IS THE NUMBER OF BARS IN THE AUDIO VISUALIZER( iTS NOT PERFECT SO I MIGHT REDUCE IT)

def estimate_vibe(track: Track) -> str:

    if track.duration <= 0:
        return "Short & Mid"
    if track.duration < 120:
        return "High"
    if track.duration < 240:
        return "Chill Vibes"
    return "Short & Mid"

async def main(page: ft.Page):
    page.title = "VI Underground - Local Music Player"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0D0D12"
    page.padding = 24
    page.window.width = 1040 #Upgraded from 900 due to the new layout and the new audio visualizer
    page.window.height= 720 #Slight Upgrade from 680



    all_tracks: list[Track] = []
    filtered_tracks: list[Track] =[]
    current_index: int = -1
    is_playing: bool = False
    visualizer_mode: str = "Bars"
    active_vibe: str = "All"
    search_query: str = ""
    anim_phase: float = 0.0

    # The malformed constructor and missing range left the equalizer list invalid.
    eq_bars: list[ft.Container] = [
        ft.Container(
            width=10,
            height=8,
            border_radius=4,
            bgcolor=PRIMARY if i % 2 == 0 else SECONDARY,
            animate=ft.Animation(200, ft.AnimationCurve.EASE_IN_OUT),
        )
        for i in range(NUM_BARS)
    ]

    visualizer_row = ft.Row(
        controls=eq_bars,
        spacing=6,
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.END,
        height=130,
    )

    mode_buttons: dict[str, ft.Container] = {}

    def set_visualizer_mode(mode: str):
        nonlocal visualizer_mode
        visualizer_mode = mode

        visualizer_row.vertical_alignment = (
            ft.CrossAxisAlignment.END if mode == "Mirror" else ft.CrossAxisAlignment.END
        )

        for m, btn in mode_buttons.items():
            is_active = m == mode
            btn.bgcolor = PRIMARY if is_active else "#1F1F2E"
            # Flet 1.1 exposes border construction on Border, not the border module.
            btn.border = ft.Border.all(1, PRIMARY if is_active else BORDER_SUBTLE)
        page.update()

    # Keep button creation outside the click handler so controls exist at startup.
    for mode_name in ["Bars", "Mirror", "Wave"]:
        btn = ft.Container(
            content=ft.Text(mode_name, size=14, weight=ft.FontWeight.W_600),
            # Flet 1.1 requires explicit sides; padding.symmetric is unavailable.
            padding=ft.Padding(left=12, right=12, top=6, bottom=6),
            border_radius=12,
            bgcolor=PRIMARY if mode_name == "Bars" else "#1F1F2E",
            border=ft.Border.all(1, PRIMARY if mode_name == "Bars" else BORDER_SUBTLE),
            on_click=lambda e, m=mode_name: set_visualizer_mode(m),
        )
        mode_buttons[mode_name] = btn

    # This loop uses main's state, so it must be nested in main for nonlocal to work.
    async def visualizer_loop():
        """Animates the equalizer bars at ~12–15 FPS while audio is playing."""
        nonlocal anim_phase
        while True:
            anim_phase += 0.35
            for i, bar in enumerate(eq_bars):
                if is_playing:
                    if visualizer_mode == "Wave":
                        # Smooth traveling sine wave across the bars
                        val = (math.sin(anim_phase + i * 0.45) + 1) / 2
                        bar.height = 14 + val * 105
                        bar.bgcolor = CYAN if i % 3 == 0 else CRIMSON
                    elif visualizer_mode == "Mirror":
                        # Symmetrical pulse stronger toward the center
                        dist_from_center = abs(i - NUM_BARS / 2) / (NUM_BARS / 2)
                        pulse = random.uniform(0.3, 1.0) * (1.15 - dist_from_center * 0.65)
                        bar.height = 14 + pulse * 105
                        bar.bgcolor = CRIMSON if i % 2 == 0 else CYAN
                    else:
                        # Classic randomized club equalizer bars
                        bar.height = random.randint(18, 120)
                        bar.bgcolor = CYAN if bar.height > 85 else CRIMSON
                else:
                    # Flat idle state when paused or stopped
                    bar.height = 6
                    bar.bgcolor = "#2D2D42"

            visualizer_row.update()
            await asyncio.sleep(0.08)

    # --- 5. Track Info & Transport Controls ---
    now_playing_title = ft.Text(
        "No track selected", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE
    )
    now_playing_artist = ft.Text(
        "Choose a music folder to start", size=13, color=TEXT_DIM
    )
    current_time_text = ft.Text("00:00", size=12, color=TEXT_DIM)
    total_time_text = ft.Text("00:00", size=12, color=TEXT_DIM)
    progress_bar = ft.ProgressBar(
        value=0, expand=True, color=CRIMSON, bgcolor="#232334"
    )
    track_count_text = ft.Text("0 tracks", size=12, color=TEXT_DIM)

    # Search input & scrollable playlist
    search_input = ft.TextField(
        hint_text="Search tracks or artists...",
        prefix_icon=ft.Icons.SEARCH,
        border_radius=10,
        bgcolor=BG_ROW,
        border_color=BORDER_SUBTLE,
        focused_border_color=CYAN,
        height=42,
        text_size=13,
        content_padding=ft.Padding(left=12, right=12, top=8, bottom=8),
        on_change=lambda e: on_search_change(e.control.value),
    )

    track_list_view = ft.ListView(expand=True, spacing=6)

    # --- 6. Audio Player Setup ---
    def on_position_changed(e: fta.AudioPositionChangeEvent):
        if current_index < 0 or current_index >= len(filtered_tracks):
            return
        pos_sec = e.position / 1000.0
        # Track stores its length as `duration`; duration_sec was not a Track field.
        dur_sec = filtered_tracks[current_index].duration
        current_time_text.value = format_duration(pos_sec)
        if dur_sec > 0:
            progress_bar.value = min(1.0, pos_sec / dur_sec)
        page.update()

    def on_state_changed(e: fta.AudioStateChangeEvent):
        nonlocal is_playing
        if e.state == fta.AudioState.PLAYING:
            is_playing = True
            play_pause_btn.icon = ft.Icons.PAUSE_CIRCLE_FILLED
        elif e.state in (fta.AudioState.PAUSED, fta.AudioState.COMPLETED):
            is_playing = False
            play_pause_btn.icon = ft.Icons.PLAY_CIRCLE_FILLED
        page.update()

    audio_player = fta.Audio(
        autoplay=False,
        volume=0.85,
        # flet-audio 0.1.0 uses singular callback parameter names.
        on_position_change=on_position_changed,
        on_state_change=on_state_changed,
    )
    # Audio is a Flet service; overlay registration leaves its client listener unbound.
    page.services.append(audio_player)

    # --- 7. Playback & Filtering Logic ---
    def apply_filters():
        """Filters all_tracks by the active vibe pill and search query."""
        nonlocal filtered_tracks
        q = search_query.strip().lower()
        filtered_tracks = [
            t
            for t in all_tracks
            if (active_vibe == "All" or estimate_vibe(t) == active_vibe)
            and (not q or q in t.title.lower() or q in t.artist.lower())
        ]
        track_count_text.value = f"{len(filtered_tracks)} tracks"
        render_track_list()
        page.update()

    def on_search_change(value: str):
        nonlocal search_query
        search_query = value
        apply_filters()

    vibe_buttons: dict[str, ft.Container] = {}

    def set_vibe(vibe: str):
        nonlocal active_vibe
        active_vibe = vibe
        for v, btn in vibe_buttons.items():
            is_active = v == vibe
            btn.bgcolor = CYAN if is_active else BG_ROW
            btn.border = ft.Border.all(1, CYAN if is_active else BORDER_SUBTLE)
            btn.content.color = BG_DARK if is_active else ft.Colors.WHITE
        apply_filters()

    for vibe_name in ["All", "High Energy", "Mid", "Chill"]:
        is_default = vibe_name == "All"
        pill = ft.Container(
            content=ft.Text(
                vibe_name,
                size=11,
                weight=ft.FontWeight.W_600,
                color=BG_DARK if is_default else ft.Colors.WHITE,
            ),
            padding=ft.Padding(left=12, right=12, top=6, bottom=6),
            border_radius=14,
            bgcolor=CYAN if is_default else BG_ROW,
            border=ft.Border.all(1, CYAN if is_default else BORDER_SUBTLE),
            on_click=lambda e, v=vibe_name: set_vibe(v),
        )
        vibe_buttons[vibe_name] = pill

    def play_track(index: int):
        nonlocal current_index
        if not filtered_tracks or index < 0 or index >= len(filtered_tracks):
            return
        current_index = index
        track = filtered_tracks[current_index]

#Added playablity to the website (FINALLY)
        file_uri = Path(track.file_path).as_uri()
        print(f"Playing track: {track.title} by {track.artist} ({file_uri})")

        audio_player.src = file_uri
        audio_player.autoplay = True
        audio_player.update()

        now_playing_title.value = track.title
        now_playing_artist.value = f"{track.artist}  •  {estimate_vibe(track)}"
        total_time_text.value = format_duration(track.duration)
        progress_bar.value = 0
        render_track_list()
        page.update()

    async def toggle_play_pause(e):
        if current_index == -1:
            if filtered_tracks:
                play_track(0)
            return
        if is_playing:
            await audio_player.pause()
        else:
            await audio_player.resume()

    def play_next(e):
        if filtered_tracks:
            play_track((current_index + 1) % len(filtered_tracks))

    def play_prev(e):
        if filtered_tracks:
            play_track((current_index - 1) % len(filtered_tracks))

    def render_track_list():
        track_list_view.controls.clear()
        for idx, track in enumerate(filtered_tracks):
            is_active = idx == current_index
            vibe = estimate_vibe(track)
            track_list_view.controls.append(
                ft.Container(
                    bgcolor="#211824" if is_active else BG_ROW,
                    border=ft.Border.all(1, CRIMSON if is_active else BORDER_SUBTLE),
                    border_radius=10,
                    padding=ft.Padding(left=12, right=12, top=10, bottom=10),
                    on_click=lambda e, i=idx: play_track(i),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=12,
                                controls=[
                                    ft.Icon(
                                        ft.Icons.GRAPHIC_EQ if is_active else ft.Icons.MUSIC_NOTE,
                                        color=CRIMSON if is_active else TEXT_DIM,
                                        size=20,
                                    ),
                                    ft.Column(
                                        spacing=1,
                                        controls=[
                                            ft.Text(
                                                track.title,
                                                size=13,
                                                weight=ft.FontWeight.W_600,
                                                color=ft.Colors.WHITE,
                                            ),
                                            ft.Text(
                                                f"{track.artist}  •  {vibe}",
                                                size=11,
                                                color=TEXT_DIM,
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            ft.Text(
                                format_duration(track.duration),
                                size=12,
                                color=CYAN if is_active else TEXT_DIM,
                            ),
                        ],
                    ),
                )
            )

    def load_folder(folder_path: str):
        nonlocal all_tracks, current_index
        all_tracks = scan_music_folder(folder_path)
        current_index = -1
        if all_tracks:
            now_playing_title.value = f"Ready — {len(all_tracks)} tracks loaded"
            now_playing_artist.value = folder_path
        else:
            now_playing_title.value = "No audio files found"
            now_playing_artist.value = folder_path
        apply_filters()

    async def pick_folder_clicked(e):
        selected_dir = await ft.FilePicker().get_directory_path(
            dialog_title="Select Your Music Folder"
        )
        if selected_dir:
            load_folder(selected_dir)

    # --- 8. Layout Assembly ---
    play_pause_btn = ft.IconButton(
        icon=ft.Icons.PLAY_CIRCLE_FILLED,
        icon_size=52,
        icon_color=CRIMSON,
        on_click=toggle_play_pause,
    )

    header = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(ft.Icons.EQUALIZER, color=CRIMSON, size=30),
                    ft.Text("VI UNDERGROUND", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ],
            ),
            # Flet 1.1 replaced ElevatedButton with the general Button control.
            ft.Button(
                "Load Folder",
                icon=ft.Icons.FOLDER_OPEN,
                bgcolor=BG_CARD,
                color=CYAN,
                on_click=pick_folder_clicked,
            ),
        ],
    )

    visualizer_card = ft.Container(
        bgcolor=BG_CARD,
        border=ft.Border.all(1, BORDER_SUBTLE),
        border_radius=14,
        padding=20,
        content=ft.Column(
            spacing=14,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("LIVE SPECTRUM", size=11, weight=ft.FontWeight.BOLD, color=CYAN),
                        ft.Row(list(mode_buttons.values()), spacing=6),
                    ],
                ),
                visualizer_row,
                ft.Divider(color=BORDER_SUBTLE, height=1),
                ft.Column(
                    spacing=4,
                    controls=[now_playing_title, now_playing_artist],
                ),
                ft.Row([current_time_text, progress_bar, total_time_text], spacing=10),
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=18,
                    controls=[
                        ft.IconButton(icon=ft.Icons.SKIP_PREVIOUS, icon_size=30, on_click=play_prev),
                        play_pause_btn,
                        ft.IconButton(icon=ft.Icons.SKIP_NEXT, icon_size=30, on_click=play_next),
                    ],
                ),
            ],
        ),
    )

    library_panel = ft.Container(
        expand=True,
        bgcolor=BG_CARD,
        border=ft.Border.all(1, BORDER_SUBTLE),
        border_radius=14,
        padding=16,
        content=ft.Column(
            expand=True,
            spacing=10,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("LIBRARY", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        track_count_text,
                    ],
                ),
                search_input,
                ft.Row(list(vibe_buttons.values()), spacing=6, wrap=True),
                track_list_view,
            ],
        ),
    )

    # Two-column desktop layout: Player/Visualizer on left, Library on right
    page.add(
        header,
        ft.Row(
            expand=True,
            spacing=16,
            controls=[
                ft.Container(width=470, content=visualizer_card),
                library_panel,
            ],
        ),
    )

    # Cancel the loop on disconnect/close so it cannot update a destroyed page.
    visualizer_task = page.run_task(visualizer_loop)

    def stop_visualizer(e):
        visualizer_task.cancel()

    page.on_disconnect = stop_visualizer
    page.on_close = stop_visualizer

    # Auto-load default Music folder on startup
    default_music = Path.home() / "Music"
    if default_music.exists():
        load_folder(str(default_music))


ft.run(main)