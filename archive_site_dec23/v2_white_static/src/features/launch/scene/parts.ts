/** Every loose part in the model. `out` is how far (mm) it sits from home when the glasses are apart:
 *  x to the wearer's left, y up, z forward. The list is in build order, so it is also the order they go back in. */
export interface Part { id: string; name: string; note: string; out: [number, number, number] }

const p = (id: string, name: string, note: string, ...out: [number, number, number]): Part => ({ id, name, note, out })
const R = 'Right arm', L = 'Left arm'

export const PARTS: Part[] = [
  p('Optician lens R', 'Lens', 'Cut by an optician', 0, 0, 62), p('Optician lens L', 'Lens', 'Cut by an optician', 0, 0, 62),
  p('Macro lens R', 'Magnifier', 'Pushes the text a metre or two away', 14, 62, 0), p('Macro lens L', 'Magnifier', 'Pushes the text a metre or two away', -14, 62, 0),
  p('Cover glass R', 'Angled glass', 'Turns the screen’s light into your eye', 0, 58, -6), p('Cover glass L', 'Angled glass', 'Turns the screen’s light into your eye', 0, 58, -6),
  p('HUD screen R', 'Screen', '0.85 inch', -26, 62, 0), p('HUD screen L', 'Screen', '0.85 inch', 26, 62, 0),
  p('Wires front', 'Wires', 'They run through the brow', 0, 34, 22),
  p('front_face', 'Front cover', 'Clicks on, no screws', 0, 0, 125),
  p('temple_R', 'Arm shell', R, -165, 0, -75),
  p('2.4 GHz antenna', 'Antenna', R, -112, 26, -75), p('Amp R', 'Amplifier', R, -112, 0, -75), p('XIAO ESP32-S3', 'Main board', 'XIAO ESP32-S3', -112, 0, -75),
  p('Main power switch', 'Power switch', R, -112, 34, -75), p('Mic 2', 'Microphone', R, -112, 0, -75), p('Wires R', 'Wires', R, -84, 0, -75),
  p('temple_L', 'Arm shell', L, 165, 0, -75),
  p('Mic 1', 'Microphone', 'Left arm', 165, 44, -75), p('SC3336 camera', 'Camera', '3 MP, 1080p video', 165, -46, -75), p('Camera ribbon (FFC)', 'Camera ribbon', 'Joins the camera to its board', 112, -30, -75),
  p('camera_cover', 'Camera cover', 'Slides in from below', 165, -88, -75),
  p('Luckfox Pico Mini A', 'Camera board', 'Luckfox Pico Mini A', 112, 0, -75), p('MT3608 boost', 'Power converter', L, 112, 0, -75), p('Amp L', 'Amplifier', L, 112, 0, -75),
  p('Mic mute switch', 'Mic switch', 'Cuts the mics’ power', 112, 34, -75), p('Camera power switch', 'Camera switch', 'Cuts the camera’s power', 112, 34, -75), p('Wires L', 'Wires', L, 84, 0, -75),
  p('Speaker R', 'Speaker', 'Sits by your right ear', -30, 0, -75), p('Speaker L', 'Speaker', 'Sits by your left ear', 30, 0, -75),
  p('Battery R', 'Battery', 'Behind your right ear', -34, 0, -75), p('Battery L', 'Battery', 'Behind your left ear', 34, 0, -75),
  p('pod_cover_R', 'Battery cover', R, -62, 0, -75), p('pod_cover_L', 'Battery cover', L, 62, 0, -75),
  p('plate_R', 'Inner plate', 'Closes the right arm', 0, 0, -75), p('plate_L', 'Inner plate', 'Closes the left arm', 0, 0, -75),
]
export const FRAME = { name: 'Frame', note: 'Everything clicks onto this' }
/** Wires are not counted as parts. The frame that never moves is. */
export const COUNT = PARTS.filter((x) => !x.id.startsWith('Wires')).length + 1
