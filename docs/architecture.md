# Architecture and serial protocol

## Data flow

1. OpenCV captures a mirrored camera image. The MediaPipe Tasks video runner returns hand landmarks, using monotonic timestamps.
2. Exactly one hand is classified. Relative geometry is evaluated in aspect-corrected image coordinates. Ambiguity deliberately returns unknown rather than forcing a command.
3. The gate starts disarmed. Neutral must remain for 350 ms; a direction must remain stable for 400 ms. A frame gap above 750 ms disarms the gate. Fist triggers Home once. No hand or unknown sends no new motion.
4. When the link is ready, send a single request. A held direction may repeat only after the previous request completes and a fresh observation is available. There is no movement queue.
5. Firmware uses a selected gait profile and then calls Otto.home(). It discards serial bytes received during the blocking action before reporting completion.
6. The host closes the serial link and latches motion off after a hardware fault. Preview recovery cannot reattach hardware in the same session.

## Transport

USB UART, 115200 baud, ASCII lines ending in LF (CR ignored by firmware).

| Host line | Firmware response / meaning |
| --- | --- |
| HELLO | OTTO_GESTURE_V1 if ready; otherwise ERR with reason |
| DO 42 1 | BUSY 42, then DONE 42 when the bounded action returns |
| TRIMS | Read-only EEPROM diagnostics |
| MAP | Current GPIO assignment |
| GAIT | Selected profile |
| PROFILE 1 / 2 / 3 | RAM-only selection, not a power unlock |

The host accepts a matching DONE request ID, times out after five seconds, detects BOOT after connection and does not retry a move. BUSY and DONE are software acknowledgements, not measured locomotion or servo feedback. Diagnostic text is not an action acknowledgement. A locked board rejects HELLO and DO. Firmware startup can reset when a serial port opens.

## Control boundary

This is operator-controlled, open-loop locomotion, not autonomous navigation. The classifier cannot measure walking distance, joint angles or electrical current. A blocked or failed servo can still produce a DONE response. A physical power disconnect is the actual way to interrupt power; the software must not be treated as a safety-rated emergency stop.
