import {
  FaceLandmarker,
  FilesetResolver,
  HandLandmarker,
  PoseLandmarker,
} from "@mediapipe/tasks-vision"

// One worker per MediaPipe model, named after it: the three run in parallel, off the main thread.
// Full URLs, so that Vite does not rewrite the runtime import done by MediaPipe.
const ASSETS_URL = `${self.location.origin}/mediapipe`
const LANDMARKERS = { pose: PoseLandmarker, hand: HandLandmarker, face: FaceLandmarker }

async function createLandmarker() {
  const model = self.name as keyof typeof LANDMARKERS
  const vision = await FilesetResolver.forVisionTasks(`${ASSETS_URL}/wasm`, true)
  return LANDMARKERS[model].createFromOptions(vision, {
    baseOptions: { modelAssetPath: `${ASSETS_URL}/models/${model}.task` },
    runningMode: "VIDEO",
    ...(model === "hand" && { numHands: 2 }),
  })
}

const landmarkerPromise = createLandmarker()

self.onmessage = async ({ data }: MessageEvent<{ image: ImageBitmap; timestampMs: number }>) => {
  try {
    const landmarker = await landmarkerPromise
    self.postMessage({ result: landmarker.detectForVideo(data.image, data.timestampMs) })
  } catch (error) {
    self.postMessage({ error: String(error) })
  } finally {
    data.image.close()
  }
}
