import asyncio
import json
import websockets

async def main():
    async with websockets.connect("ws://localhost:8880/ws", max_size=4*1024*1024) as ws:
        print("server:", await ws.recv())
        await ws.send(json.dumps({"type":"start","voice":"zf_001","speed":1.0}))
        print("start:", await ws.recv())
        await ws.send(json.dumps({"type":"text","text":"你好，WebSocket 实时合成测试！"}))
        while True:
            message = await ws.recv()
            if isinstance(message, bytes):
                print("PCM frame:", len(message))
                continue
            event = json.loads(message)
            print(event)
            if event["type"] == "audio_end":
                await ws.send(json.dumps({"type":"finish"}))
            if event["type"] == "done":
                break

if __name__ == "__main__":
    asyncio.run(main())
