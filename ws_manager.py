import json
import asyncio
from pathlib import Path
from typing import Optional, Dict, Set
from fastapi import WebSocket
from parsers import parse, detect_format, ParseResult

class WebSocketManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.current_file: Optional[Path] = None
        self._self_write_flag = False

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        print(f"Client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        print(f"Client disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """Send message to all connected clients."""
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception as e:
                print(f"Error sending message: {e}")

    async def handle_message(self, websocket: WebSocket, data: dict):
        """Handle incoming WebSocket message."""
        msg_type = data.get('type')

        if msg_type == 'load':
            # Load a file
            path = data.get('path')
            if path:
                await self.load_file(path)
                await self.broadcast_quiz_update()

        elif msg_type == 'save':
            # Save editor content to file
            content = data.get('content', '')
            filename = data.get('filename', 'quiz.gift')

            if self.current_file is None:
                # No file loaded, save to temp/new file
                self.current_file = Path(filename)

            self._self_write_flag = True
            try:
                self.current_file.parent.mkdir(parents=True, exist_ok=True)
                self.current_file.write_text(content, encoding='utf-8')
                print(f"File saved: {self.current_file}")
            except Exception as e:
                print(f"Error saving file: {e}")
                await websocket.send_text(json.dumps({
                    'type': 'error',
                    'message': f'Failed to save file: {str(e)}'
                }))
            finally:
                self._self_write_flag = False

            # Re-parse and broadcast
            await self.broadcast_quiz_update()

    async def load_file(self, path: str):
        """Load a quiz file."""
        try:
            file_path = Path(path)
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {path}")

            self.current_file = file_path
            print(f"File loaded: {file_path}")
        except Exception as e:
            print(f"Error loading file: {e}")

    async def broadcast_quiz_update(self):
        """Parse current file and broadcast the quiz data."""
        if not self.current_file or not self.current_file.exists():
            return

        try:
            content = self.current_file.read_text(encoding='utf-8')
            format_type = detect_format(self.current_file.name, content)

            # Parse the content
            result = parse(content, format_type)

            # Convert questions to dict for JSON serialization
            questions_data = []
            for q in result.questions:
                q_dict = {
                    'text': q.text,
                    'type': q.type,
                    'options': [
                        {
                            'text': opt.text,
                            'correct': opt.correct,
                            'feedback': opt.feedback
                        }
                        for opt in q.options
                    ],
                    'is_multiple_select': q.is_multiple_select
                }
                if q.correct_answer:
                    q_dict['correct_answer'] = q.correct_answer
                if q.tolerance:
                    q_dict['tolerance'] = q.tolerance
                questions_data.append(q_dict)

            # Convert errors to dict
            errors_data = [
                {'line': e.line, 'message': e.message}
                for e in result.errors
            ]

            # Broadcast update
            message = {
                'type': 'update',
                'format': format_type,
                'filename': self.current_file.name,
                'questions': questions_data,
                'errors': errors_data
            }

            await self.broadcast(message)

        except Exception as e:
            print(f"Error parsing file: {e}")
            error_msg = {
                'type': 'error',
                'message': f'Error parsing file: {str(e)}'
            }
            await self.broadcast(error_msg)

# Global manager instance
manager = WebSocketManager()
