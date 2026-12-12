import type {
  FaceLandmarkerResult,
  HandLandmarkerResult,
  NormalizedLandmark,
  PoseLandmarkerResult,
} from "@mediapipe/tasks-vision"

// Must reproduce the extraction used to train the model: a different order or
// model file raises no error, it only makes predictions wrong.
//   0-20  hand next to pose wrist 15 | 21-41 hand next to pose wrist 16
//   42-74 pose (33 points)           | 75-95 face (21 points below)
// Coordinates stay raw: the backend does the trimming, normalization and resampling.
const POINT_COUNT = 96
const HAND_SIZE = 21
const POSE_OFFSET = 42
const FACE_OFFSET = 75
const POSE_WRISTS = [15, 16] as const
const FACE_LANDMARK_INDICES = [
  61, 291, 13, 14, 78, 308, 70, 105, 300, 334, 33, 133, 362, 263, 1, 4, 5, 10, 152, 234, 454,
]

export type FrameLandmarks = {
  points: number[][]
  valid: boolean[]
}

type Results = {
  pose: PoseLandmarkerResult
  hand: HandLandmarkerResult
  face: FaceLandmarkerResult
}

type Detector = <K extends keyof Results>(
  model: K,
  image: ImageBitmap,
  timestampMs: number,
) => Promise<Results[K]>

let detector: Detector | null = null

function createDetector(): Detector {
  // After a failure, the next image reloads the models.
  const discard = () => {
    if (detector === detect) detector = null
  }
  const createWorker = (name: keyof Results) => {
    const worker = new Worker(new URL("./landmarkWorker.ts", import.meta.url), {
      type: "module",
      name,
    })
    // Each worker answers in the order it receives images.
    const pending: { resolve: (result: never) => void; reject: (error: Error) => void }[] = []
    worker.onmessage = ({ data }) => {
      const request = pending.shift()
      if (data.result) return request?.resolve(data.result as never)
      discard()
      request?.reject(new Error(data.error))
    }
    worker.onerror = () => {
      discard()
      pending.splice(0).forEach((request) => request.reject(new Error(`${name} worker failed`)))
    }
    return { worker, pending }
  }
  const workers = {
    pose: createWorker("pose"),
    hand: createWorker("hand"),
    face: createWorker("face"),
  }

  const detect: Detector = (model, image, timestampMs) =>
    new Promise((resolve, reject) => {
      workers[model].pending.push({ resolve, reject })
      workers[model].worker.postMessage({ image, timestampMs })
    })
  return detect
}

/** Starts loading the models, so that the first analysis does not wait for them. */
export function preloadLandmarkExtractor(): void {
  detector ??= createDetector()
}

function distance(a: NormalizedLandmark, b: NormalizedLandmark): number {
  return Math.hypot(a.x - b.x, a.y - b.y)
}

/** Tells, for each detected hand, whether it goes in the first (0) or second (1) hand slot. */
function assignHandSlots(result: HandLandmarkerResult, pose?: NormalizedLandmark[]): number[] {
  if (!pose) {
    return result.handedness.map((categories) => (categories[0]?.categoryName === "Left" ? 0 : 1))
  }
  const costs = result.landmarks.map((hand) =>
    POSE_WRISTS.map((wrist) => distance(hand[0]!, pose[wrist]!)),
  ) as [number, number][]
  const [first, second] = costs
  if (first && second) {
    return first[0] + second[1] <= first[1] + second[0] ? [0, 1] : [1, 0]
  }
  return costs.map(([left, right]) => (left <= right ? 0 : 1))
}

/** Images must be sent in order, with increasing timestamps. */
export async function detectFrame(
  image: ImageBitmap,
  timestampMs: number,
): Promise<FrameLandmarks> {
  const detect = (detector ??= createDetector())
  const results = Promise.all([
    detect("pose", image, timestampMs),
    detect("hand", image, timestampMs),
    detect("face", image, timestampMs),
  ])
  image.close() // Each worker received its own copy.
  const [poseResult, hands, faceResult] = await results
  const pose = poseResult.landmarks[0]
  const face = faceResult.faceLandmarks[0]

  const points = Array.from({ length: POINT_COUNT }, () => [0, 0, 0])
  const valid = new Array<boolean>(POINT_COUNT).fill(false)
  const write = (offset: number, landmarks: NormalizedLandmark[]) => {
    landmarks.forEach(({ x, y, z }, i) => {
      points[offset + i] = [x, y, z]
      valid[offset + i] = true
    })
  }

  if (pose) write(POSE_OFFSET, pose)
  const slots = assignHandSlots(hands, pose)
  hands.landmarks.forEach((hand, i) => write(slots[i]! * HAND_SIZE, hand))
  if (face) {
    write(
      FACE_OFFSET,
      FACE_LANDMARK_INDICES.map((index) => face[index]!),
    )
  }

  return { points, valid }
}
