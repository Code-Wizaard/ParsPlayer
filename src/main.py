#!/usr/bin/env python3
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gst", "1.0")
from gi.repository import Gtk, Adw, Gst, Gdk, GLib # type: ignore
import os
from mutagen import File as MutagenFile

Adw.init()
Gst.init(None)



class ParsPlayer(Adw.Application):
    def __init__(self):
        super().__init__(application_id="com.vzaard.parsplayer")
        self.connect("activate", self.on_activate)

    def on_activate(self, app):
        win = MainWindow(app)
        win.present()


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.set_title("Pars Player")
        self.set_default_size(1000, 600)
        self.update_timer_id = None

        self.main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.main_box.set_vexpand(True)

        header = Adw.HeaderBar()
        about_btn = Gtk.Button()
        about_btn.set_icon_name("help-about-symbolic")
        about_btn.connect("clicked", self.show_about)
        header.pack_start(about_btn)
        self.main_box.append(header)

        
        self.player = Gst.ElementFactory.make("playbin", "player")
        self.current_song = None
        self.song_list = []
        self.is_playing = False
        self.shuffle = False
        self.repeat = "off"  # off, one, all

        
        
        self.split_view = Adw.NavigationSplitView()
        self.split_view.set_show_content(True)  
        self.split_view.set_min_sidebar_width(250)  
        self.split_view.set_max_sidebar_width(400)  
        self.split_view.set_vexpand(True)
        self.main_box.append(self.split_view)
        self.set_content(self.main_box)

        
        self.build_sidebar()

        
        self.build_content()

    def build_sidebar(self):
        sidebar = Adw.NavigationPage()
        sidebar.set_title("کتابخانه")
        sidebar.set_vexpand(True)

        
        list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        list_box.set_margin_top(12)
        list_box.set_margin_start(12)
        list_box.set_margin_end(12)
        list_box.set_vexpand(True)
        list_box.set_hexpand(True)

        
        add_btn = Gtk.Button()
        add_btn.set_label("اضافه کردن آهنگ")
        add_btn.set_icon_name("list-add-symbolic")
        add_btn.connect("clicked", self.add_song)
        list_box.append(add_btn)

        
        self.sidebar_listbox = Gtk.ListBox()
        self.sidebar_listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.sidebar_listbox.connect("row-selected", self.on_sidebar_song_selected)
        list_box.append(self.sidebar_listbox)

        sidebar.set_child(list_box)
        self.split_view.set_sidebar(sidebar)

    def build_content(self):
        content = Adw.NavigationPage()
        content.set_title("در حال پخش")

        
        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content_box.set_margin_top(24)
        content_box.set_margin_start(24)
        content_box.set_margin_end(24)
        content_box.set_margin_bottom(24)
        content_box.set_hexpand(True)
        content_box.set_vexpand(True)

        
        self.cover_image = Gtk.Image()
        self.cover_image.set_pixel_size(300)
        self.cover_image.set_halign(Gtk.Align.CENTER)
        self.cover_image.set_valign(Gtk.Align.CENTER)
        self.cover_image.set_from_icon_name("audio-x-generic-symbolic")
        content_box.append(self.cover_image)

        
        self.title_label = Gtk.Label()
        self.title_label.set_markup("<big><b>هیچ آهنگی پخش نمی‌شود</b></big>")
        self.title_label.set_halign(Gtk.Align.CENTER)
        self.title_label.set_margin_top(12)
        content_box.append(self.title_label)

        self.artist_label = Gtk.Label()
        self.artist_label.set_markup("<i>انتخاب کنید</i>")
        self.artist_label.set_halign(Gtk.Align.CENTER)
        content_box.append(self.artist_label)

        
        self.build_player_controls(content_box)

        content.set_child(content_box)
        self.split_view.set_content(content)

    def build_player_controls(self, parent_box):
        controls_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        controls_box.set_halign(Gtk.Align.CENTER)
        controls_box.set_margin_top(32)

        
        prev_btn = Gtk.Button()
        prev_btn.set_icon_name("media-skip-backward-symbolic")
        prev_btn.connect("clicked", self.play_previous)
        controls_box.append(prev_btn)

        self.play_btn = Gtk.Button()
        self.play_btn.set_icon_name("media-playback-start-symbolic")
        self.play_btn.connect("clicked", self.toggle_playback)
        controls_box.append(self.play_btn)

        next_btn = Gtk.Button()
        next_btn.set_icon_name("media-skip-forward-symbolic")
        next_btn.connect("clicked", self.play_next)
        controls_box.append(next_btn)

        
        self.shuffle_btn = Gtk.Button()
        self.shuffle_btn.set_icon_name("media-playlist-shuffle-symbolic")
        self.shuffle_btn.connect("clicked", self.toggle_shuffle)
        controls_box.append(self.shuffle_btn)

        
        self.repeat_btn = Gtk.Button()
        self.repeat_btn.set_icon_name("media-playlist-consecutive-symbolic")
        self.repeat_btn.connect("clicked", self.toggle_repeat)
        controls_box.append(self.repeat_btn)

        
        self.volume_scale = Gtk.Scale()
        self.volume_scale.set_orientation(Gtk.Orientation.HORIZONTAL)
        self.volume_scale.set_range(0, 100)
        self.volume_scale.set_value(70)
        self.volume_scale.set_size_request(150, -1)
        self.volume_scale.connect("value-changed", self.on_volume_changed)
        controls_box.append(self.volume_scale)

        
        self.progress_scale = Gtk.Scale()
        self.progress_scale.set_orientation(Gtk.Orientation.HORIZONTAL)
        self.progress_scale.set_range(0, 100)
        self.progress_scale.set_value(0)
        self.progress_scale.set_hexpand(True)
        self.progress_scale.set_sensitive(False)  # تا وقتی آهنگ نداره
        self.progress_scale.connect("value-changed", self.on_progress_changed)
        parent_box.append(self.progress_scale)

        
        self.time_label = Gtk.Label()
        self.time_label.set_markup("<small>00:00 / 00:00</small>")
        self.time_label.set_halign(Gtk.Align.CENTER)
        self.time_label.set_margin_top(6)
        parent_box.append(self.time_label)

        parent_box.append(controls_box)

    def start_progress_update(self):
        if self.update_timer_id:
            GLib.source_remove(self.update_timer_id)
        self.update_timer_id = GLib.timeout_add(500, self.update_progress)

    def update_progress(self):
        if not self.current_song or not self.is_playing:
            return True

        success, duration = self.player.query_duration(Gst.Format.TIME)
        success, position = self.player.query_position(Gst.Format.TIME)

        if success and duration > 0:
            progress = (position / duration) * 100
            self.progress_scale.set_value(progress)
            self.progress_scale.set_sensitive(True)

            pos_sec = position // 1_000_000_000
            dur_sec = duration // 1_000_000_000
            self.time_label.set_markup(
                f"<small>{self.format_time(pos_sec)} / {self.format_time(dur_sec)}</small>"
            )
        return True

    def format_time(self, seconds):
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"

    def on_progress_changed(self, scale):
        if not self.current_song:
            return
        value = scale.get_value()
        success, duration = self.player.query_duration(Gst.Format.TIME)
        if success:
            seek_time = (value / 100) * duration
            self.player.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH, seek_time)

    def add_song(self, button):
        dialog = Gtk.FileChooserDialog(
            title="انتخاب آهنگ",
            action=Gtk.FileChooserAction.OPEN
        )
        dialog.set_transient_for(self)
        dialog.set_modal(True)
        dialog.add_buttons("لغو", Gtk.ResponseType.CANCEL, "باز کردن", Gtk.ResponseType.ACCEPT)

        filter_audio = Gtk.FileFilter()
        filter_audio.set_name("فایل‌های صوتی")
        filter_audio.add_mime_type("audio/*")
        dialog.set_filter(filter_audio)

        dialog.connect("response", self.on_file_dialog_response)
        dialog.present()

    def on_file_dialog_response(self, dialog, response):
        if response == Gtk.ResponseType.ACCEPT:
            file = dialog.get_file()
            if file:
                path = file.get_path()
                name = file.get_basename()
                self.song_list.append({"path": path, "name": name})
                self.update_sidebar_list()
        dialog.destroy()

    def update_sidebar_list(self):
        while row := self.sidebar_listbox.get_row_at_index(0):
            self.sidebar_listbox.remove(row)

        for i, song in enumerate(self.song_list):
            row = Adw.ActionRow()
            row.set_title(song["name"])

            
            remove_btn = Gtk.Button()
            remove_btn.set_icon_name("edit-delete-symbolic")
            remove_btn.add_css_class("flat")
            remove_btn.connect("clicked", lambda b, idx=i: self.remove_song(idx))
            row.add_suffix(remove_btn)

            self.sidebar_listbox.append(row)

    def remove_song(self, index):
        if 0 <= index < len(self.song_list):
            del self.song_list[index]
            self.update_sidebar_list()
            if self.current_song and self.current_song.get("path") == self.song_list[index]["path"] if index < len(self.song_list) else True:
                self.current_song = None
                self.reset_player_ui()

    def on_sidebar_song_selected(self, listbox, row):
        if row:
            index = row.get_index()
            self.play_song_index(index)

    def play_song_index(self, index):
        if 0 <= index < len(self.song_list):
            
            self.player.set_state(Gst.State.NULL)
            if self.update_timer_id:
                GLib.source_remove(self.update_timer_id)
                self.update_timer_id = None

            
            self.current_song = self.song_list[index]
            self.update_player_ui()

            
            self.player.set_property("uri", f"file://{self.current_song['path']}")

            
            self.player.set_state(Gst.State.PLAYING)
            self.is_playing = True
            self.play_btn.set_icon_name("media-playback-pause-symbolic")

            
            self.start_progress_update()

    def update_player_ui(self):
        if not self.current_song:
            return

        path = self.current_song["path"]
        name = self.current_song["name"]


        cover = self.get_cover_art(path)
        if cover:
            self.cover_image.set_from_file(cover)
        else:
            self.cover_image.set_from_icon_name("audio-x-generic-symbolic")


        try:
            audio = MutagenFile(path)
            title = audio.get("title", [name])[0]
            artist = audio.get("artist", ["ناشناس"])[0]
        except:
            title = name
            artist = "ناشناس"

        self.title_label.set_markup(f"<big><b>{title}</b></big>")
        self.artist_label.set_markup(f"<i>{artist}</i>")

    def get_cover_art(self, path):
        try:
            audio = MutagenFile(path)
            if audio and audio.pictures:
                cover_data = audio.pictures[0].data
                texture = Gdk.Texture.new_from_bytes(GLib.Bytes.new(cover_data))
                self.cover_image.set_from_paintable(texture)
                return None
        except:
            pass
        return None

    def toggle_playback(self, button):
        if not self.current_song:
            return
        self.is_playing = not self.is_playing
        if self.is_playing:
            self.player.set_state(Gst.State.PLAYING)
            self.play_btn.set_icon_name("media-playback-pause-symbolic")
            self.start_progress_update()
        else:
            self.player.set_state(Gst.State.PAUSED)
            self.play_btn.set_icon_name("media-playback-start-symbolic")
            if self.update_timer_id:
                GLib.source_remove(self.update_timer_id)
                self.update_timer_id = None

    def play_previous(self, button):
        if not self.current_song:
            return
        idx = self.song_list.index(self.current_song)
        idx = (idx - 1) % len(self.song_list)
        self.play_song_index(idx)
        self.start_progress_update()

    def play_next(self, button):
        if not self.current_song:
            return
        idx = self.song_list.index(self.current_song)
        idx = (idx + 1) % len(self.song_list)
        self.play_song_index(idx)
        self.start_progress_update()

    def toggle_shuffle(self, button):
        self.shuffle = not self.shuffle
        self.shuffle_btn.add_css_class("accent") if self.shuffle else self.shuffle_btn.remove_css_class("accent")

    def toggle_repeat(self, button):
        modes = ["off", "one", "all"]
        idx = (modes.index(self.repeat) + 1) % 3
        self.repeat = modes[idx]
        self.repeat_btn.set_icon_name(
            "media-playlist-repeat-symbolic" if self.repeat == "all" else
            "media-playlist-repeat-song-symbolic" if self.repeat == "one" else
            "media-playlist-consecutive-symbolic"
        )

    def on_volume_changed(self, scale):
        volume = scale.get_value() / 100.0
        self.player.set_property("volume", volume)

    def show_about(self, btn):
        about_win = Adw.AboutWindow()
        about_win.set_application_icon("media-playback-start-symbolic")
        about_win.set_application_name("Pars Player")
        about_win.set_developer_name("Aydin Rahbaran")
        about_win.set_version("1.0")
        about_win.set_comments("A modern and beautiful music player made for Linux")
        about_win.set_website("https://codewizaard.ir")
        about_win.set_transient_for(self)
        about_win.set_modal(True)
        about_win.present()



# ---- run -----
app = ParsPlayer()
app.run()