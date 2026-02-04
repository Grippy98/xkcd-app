"""XKCD comic viewer application.

Browse and view XKCD comics stored locally. Navigate through comics
using arrow keys.
"""

import sys
if "core" not in sys.path: sys.path.append("core")
from core import app
import lvgl as lv
import os
import json
import input
import time

class XKCDApp(app.App):
    def __init__(self):
        super().__init__("XKCD")
        self.screen = None
        self.current_id = 0
        self.latest_id = 0
        self.title_lbl = None
        self.img_obj = None
        self.caption_lbl = None
        self.loading = False
        self.last_key_time = 0
        self.img_dsc = None
        self.img_data = None
        # Track cached files for cleanup
        self.cached_files = []
        # Target resolution for comics (full screen)
        self.comic_width = 400
        self.comic_height = 280
        
    def run_command(self, cmd):
        try:
            tmp_file = "/tmp/xkcd_cmd.out"
            os.system(f"{cmd} > {tmp_file} 2>&1")
            output = ""
            try:
                with open(tmp_file, 'r') as f:
                    output = f.read()
            except: pass
            return output
        except Exception as e:
            print(f"Error running cmd '{cmd}': {e}")
            return None

    def log(self, msg):
        try:
            with open('/tmp/xkcd_debug.txt', 'a') as f:
                f.write(f"{time.time()}: {msg}\n")
        except: pass

    def enter(self, on_exit=None):
        try:
            self.on_exit = on_exit

            # Clean up any leftover cached files from previous runs
            try:
                import glob
                old_cache_files = glob.glob("/tmp/xkcd_*")
                for f in old_cache_files:
                    try:
                        os.remove(f)
                    except:
                        pass
            except:
                pass  # glob might not be available in MicroPython

            # Reset Log
            try:
                with open('/tmp/xkcd_debug.txt', 'w') as f:
                    f.write("Starting XKCD\n")
            except: pass
            
            try:
                lv.lodepng_init()
                lv.tjpgd_init()
            except: pass

            self.screen = lv.obj()
            self.screen.set_style_bg_color(lv.color_white(), 0)
            self.screen.set_style_bg_opa(lv.OPA.COVER, 0)
            lv.screen_load(self.screen)
            
            # Title at very top
            self.title_lbl = lv.label(self.screen)
            self.title_lbl.set_width(400)
            self.title_lbl.set_style_text_align(lv.TEXT_ALIGN.CENTER, 0)
            self.title_lbl.set_style_text_color(lv.color_black(), 0)
            self.title_lbl.align(lv.ALIGN.TOP_MID, 0, 2)
            try:
                self.title_lbl.set_style_text_font(lv.font_montserrat_16, 0)
            except: pass
            
            # Image container
            self.img_cont = lv.obj(self.screen)
            self.img_cont.set_size(400, 220)
            self.img_cont.align(lv.ALIGN.TOP_MID, 0, 18)
            self.img_cont.set_style_border_width(0, 0)
            
            # White background for safety
            self.img_cont.set_style_bg_color(lv.color_white(), 0)
            self.img_cont.set_style_bg_opa(lv.OPA.COVER, 0)
                
            self.img_cont.set_style_radius(0, 0)
            self.img_cont.set_style_pad_all(0, 0)
            # Force scrollable
            self.img_cont.add_flag(lv.obj.FLAG.SCROLLABLE)
            
            # Caption at bottom
            self.caption_lbl = lv.label(self.screen)
            self.caption_lbl.set_width(380)
            self.caption_lbl.set_style_text_align(lv.TEXT_ALIGN.CENTER, 0)
            self.caption_lbl.set_style_text_color(lv.color_black(), 0)
            try:
                self.caption_lbl.set_long_mode(lv.LABEL_LONG.WRAP)
            except:
                pass  # Ignore if not available
            self.caption_lbl.align(lv.ALIGN.BOTTOM_MID, 0, -5)
            try:
                self.caption_lbl.set_style_text_font(lv.font_montserrat_14, 0)
            except: pass

            if input.driver and input.driver.group:
                input.driver.group.remove_all_objs()
                input.driver.group.add_obj(self.screen)
                lv.group_focus_obj(self.screen)
                
            self.screen.add_event_cb(self.on_key, lv.EVENT.KEY, None)

            # Show instructions
            self.caption_lbl.set_text("LEFT/RIGHT: Navigate | UP/DOWN: Scroll | ESC: Exit")
            self.show_message("Fetching latest comic...")
            lv.refr_now(None)
            lv.async_call(lambda _: self.fetch_comic(), None)
            
        except Exception as e:
            with open('/tmp/xkcd_crash.txt', 'w') as f:
                import sys
                sys.print_exception(e, f)
            print(f"XKCD Enter Error: {e}")
            if on_exit: on_exit()

    def show_message(self, text):
        self.log(f"Show Message: {text}")
        self.title_lbl.set_text(text)
        if self.img_obj:
            try:
                self.img_obj.delete()
            except: pass
            self.img_obj = None
        self.caption_lbl.set_text("")
        self.img_dsc = None
        self.img_data = None
        import gc
        gc.collect()

    def fetch_comic(self, comic_id=None):
        if self.loading: return
        self.loading = True
        
        url = "https://xkcd.com/info.0.json"
        if comic_id:
            url = f"https://xkcd.com/{comic_id}/info.0.json"
            
        self.log(f"Fetching: {url}")
        res = self.run_command(f"curl -sL {url}")
        
        if not res or not res.strip().startswith("{"):
            self.log(f"Fetch failed or bad JSON: {res[:50] if res else 'None'}")
            self.show_message("Network Error")
            self.loading = False
            return

        try:
            data = json.loads(res)
            self.current_id = data.get("num", 0)
            if not comic_id:
                self.latest_id = self.current_id
                
            title = data.get("title", "Unknown")
            img_url = data.get("img", "")
            alt = data.get("alt", "")
            
            self.log(f"Got Comic #{self.current_id}: {title}, Img: {img_url}")

            # Show navigation hints in title
            nav_hint = f"[{self.current_id}/{self.latest_id}]"
            self.title_lbl.set_text(f"{nav_hint} {title}")
            self.caption_lbl.set_text(alt)
            
            if img_url:
                # Extract extension, handling query parameters
                ext = img_url.split("?")[0].split(".")[-1].lower()
                # Default to png if extension is weird
                if ext not in ["png", "jpg", "jpeg", "gif"]:
                    ext = "png"
                path = f"/tmp/xkcd_{self.current_id}.{ext}"
                
                try:
                    os.stat(path)
                    self.log("Using cached image")
                except:
                    self.log("Downloading image...")
                    self.run_command(f"curl -sL {img_url} -o {path}")
                
                self.display_image(path)
            else:
                self.show_message("No Image Found")
                self.loading = False
                
        except Exception as e:
            self.log(f"JSON/Processing Error: {e}")
            self.show_message(f"Parse Error: {e}")
            self.loading = False

    def display_image(self, path):
        try:
            self.log(f"Displaying: {path}")
            if self.img_obj:
                try:
                    self.img_obj.delete()
                except: pass
                self.img_obj = None

            self.img_dsc = None
            self.img_data = None
            try:
                import gc
                gc.collect()
                self.log(f"GC Free: {gc.mem_free()}")
            except: pass

            lv.refr_now(None)

            try:
                # Check if source image exists
                try:
                    st = os.stat(path)
                    self.log(f"File Size: {st[6]}")
                    if st[6] == 0: raise Exception("Empty file")
                except Exception as e:
                    raise Exception(f"File check failed: {e}")

                # Convert to binary format for proper E-ink display
                bin_path = path + ".dither.bin"

                # Check if already converted
                try:
                    os.stat(bin_path)
                    self.log("Using cached conversion")
                except:
                    # Need to convert
                    self.log("Converting image...")
                    # Check if img2bin exists
                    try:
                        os.stat("./img2bin")
                    except:
                        self.show_message("img2bin tool not found!")
                        self.loading = False
                        return

                    # Convert with 'contain' mode to preserve aspect ratio
                    cmd = f"./img2bin \"{path}\" \"{bin_path}\" {self.comic_width} {self.comic_height} contain"
                    res = os.system(cmd)

                    if res != 0:
                        self.show_message("Conversion failed!")
                        self.loading = False
                        return

                    self.log("Conversion complete")

                # Track for cleanup
                if path not in self.cached_files:
                    self.cached_files.append(path)
                if bin_path not in self.cached_files:
                    self.cached_files.append(bin_path)

                # Load the binary image
                self.load_binary_image(bin_path)

            except Exception as e:
                self.log(f"Display Exception: {e}")
                self.show_message(f"Display Error: {e}")
                self.loading = False
        except Exception as e:
             with open('/tmp/xkcd_crash.txt', 'a') as f:
                 import sys
                 sys.print_exception(e, f)
             print(f"Display Image Crash: {e}")
            
    def load_binary_image(self, bin_path):
        """Load and display a binary image file."""
        try:
            self.log(f"Loading binary: {bin_path}")

            with open(bin_path, 'rb') as f:
                data = f.read()

            # Determine dimensions from file size
            if len(data) == self.comic_width * self.comic_height:
                img_w, img_h = self.comic_width, self.comic_height
            else:
                # Try to infer dimensions
                try:
                    import math
                    size = len(data)
                    sqrt_size = int(math.sqrt(size))
                    if sqrt_size * sqrt_size == size:
                        img_w, img_h = sqrt_size, sqrt_size
                    else:
                        # Fall back to expected dimensions
                        img_w, img_h = self.comic_width, self.comic_height
                except:
                    # Fall back to expected dimensions if math not available
                    img_w, img_h = self.comic_width, self.comic_height

            self.log(f"Image dimensions: {img_w}x{img_h}")

            # Create image descriptor
            dsc = lv.image_dsc_t()
            try:
                dsc.header.magic = lv.IMAGE_HEADER_MAGIC
            except AttributeError:
                dsc.header.magic = 0x19  # Default LV_IMAGE_HEADER_MAGIC value
            try:
                dsc.header.cf = lv.COLOR_FORMAT.L8
            except AttributeError:
                try:
                    dsc.header.cf = lv.COLOR_FORMAT_L8
                except AttributeError:
                    dsc.header.cf = 0x08  # L8 format value
            dsc.header.w = img_w
            dsc.header.h = img_h
            dsc.data_size = len(data)
            dsc.data = data
            self.img_data = data  # Keep reference

            # Create and display image
            self.img_obj = lv.image(self.img_cont)
            self.img_obj.set_src(dsc)
            self.img_obj.center()

            # Reset scroll position
            try:
                self.img_cont.scroll_to(0, 0, lv.ANIM_OFF)
            except:
                try:
                    # Try alternative without animation parameter
                    self.img_cont.scroll_to(0, 0, 0)
                except:
                    pass  # Ignore if scroll_to not available

            # Force refresh
            lv.refr_now(None)

            self.loading = False
            self.log("Display complete")

        except Exception as e:
            import sys
            error_detail = str(e)
            try:
                import io
                s = io.StringIO()
                sys.print_exception(e, s)
                error_detail = s.getvalue()
            except:
                pass
            self.log(f"Load binary error: {error_detail}")
            self.show_message(f"Load Error: {str(e)[:50]}")
            self.loading = False

    def on_key(self, e):
        try:
            key = e.get_key()
            now = time.time()
            
            if key == lv.KEY.ESC:
                self.exit()
            elif key == lv.KEY.DOWN:
                self.log("Key DOWN")
                self.img_cont.scroll_by(0, -40, 1) # 1 = ON
            elif key == lv.KEY.UP:
                self.log("Key UP")
                self.img_cont.scroll_by(0, 40, 1) # 1 = ON
            elif key == lv.KEY.LEFT:
                self.log(f"Key LEFT - loading={self.loading}, current={self.current_id}")
                if self.loading:
                    self.log("Blocked: still loading")
                elif (now - self.last_key_time) <= 0.15:
                    self.log("Blocked: debounce")
                elif self.current_id <= 1:
                    self.log("Blocked: at first comic")
                else:
                    self.last_key_time = now
                    self.show_message(f"Loading #{self.current_id - 1}...")
                    lv.refr_now(None)
                    lv.async_call(lambda _: self.fetch_comic(self.current_id - 1), None)
            elif key == lv.KEY.RIGHT:
                self.log(f"Key RIGHT - loading={self.loading}, current={self.current_id}, latest={self.latest_id}")
                if self.loading:
                    self.log("Blocked: still loading")
                elif (now - self.last_key_time) <= 0.15:
                    self.log("Blocked: debounce")
                elif self.current_id >= self.latest_id:
                    self.log("Blocked: at latest comic")
                else:
                    self.last_key_time = now
                    self.show_message(f"Loading #{self.current_id + 1}...")
                    lv.refr_now(None)
                    lv.async_call(lambda _: self.fetch_comic(self.current_id + 1), None)
        except Exception as e:
             with open('/tmp/xkcd_crash.txt', 'a') as f:
                 import sys
                 sys.print_exception(e, f)
             print(f"On Key Crash: {e}")

    def exit(self):
        # Clean up cached files
        self.log(f"Cleaning up {len(self.cached_files)} cached files")
        for cached_file in self.cached_files:
            try:
                os.remove(cached_file)
                self.log(f"Removed: {cached_file}")
            except Exception as e:
                self.log(f"Failed to remove {cached_file}: {e}")

        self.cached_files = []

        if self.on_exit:
            self.on_exit()
