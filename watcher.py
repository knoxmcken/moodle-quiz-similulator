import asyncio
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import time

class QuizFileHandler(FileSystemEventHandler):
    def __init__(self, ws_manager, loop):
        self.ws_manager = ws_manager
        self.loop = loop
        self.debounce_timeout = None
        self.last_event_time = {}

    def on_modified(self, event):
        """Handle file modification."""
        if event.is_directory:
            return

        # Check if this is the file we're watching
        if self.ws_manager.current_file:
            event_path = Path(event.src_path)
            if event_path.resolve() == self.ws_manager.current_file.resolve():
                # Skip if this is a self-write
                if self.ws_manager._self_write_flag:
                    print(f"Ignoring self-write: {event_path}")
                    return

                # Debounce rapid changes
                now = time.time()
                file_key = str(event_path)

                if file_key in self.last_event_time:
                    if now - self.last_event_time[file_key] < 0.2:
                        # Too soon, reschedule
                        if self.debounce_timeout:
                            self.loop.call_later(self.debounce_timeout[0], self.debounce_timeout[1])
                        return

                self.last_event_time[file_key] = now

                print(f"File modified: {event_path}")

                # Schedule update on the event loop
                asyncio.run_coroutine_threadsafe(
                    self.ws_manager.broadcast_quiz_update(),
                    self.loop
                )

def start_file_watcher(ws_manager, loop):
    """Start the file system watcher."""
    handler = QuizFileHandler(ws_manager, loop)
    observer = Observer()

    # Watch the current file's directory
    if ws_manager.current_file:
        watch_path = str(ws_manager.current_file.parent)
        observer.schedule(handler, watch_path, recursive=False)
        print(f"Started watching: {watch_path}")

    observer.start()
    return observer

def update_watcher(observer, ws_manager):
    """Update the watcher when the current file changes."""
    observer.stop()
    observer.join()
    # Restart with new file
    # This would be called from the WebSocket handler when loading a new file
    pass
