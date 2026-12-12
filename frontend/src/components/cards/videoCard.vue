<template>
  <div class="card video-card" :style="{ aspectRatio }">
    <video
      v-show="cameraActive"
      ref="cameraVideo"
      class="media mirrored"
      autoplay
      muted
      playsinline
    />
    <video
      v-if="!cameraActive"
      ref="sourceVideo"
      class="media"
      :src="videoSrc"
      controls
      playsinline
      autoplay
      loop
      @loadedmetadata="onSourceLoaded"
    />

    <div v-if="isRecording" class="recording-indicator">● REC</div>
    <div v-if="errorMessage" class="camera-error">{{ errorMessage }}</div>
  </div>
</template>
<script setup lang="ts">
import { ref, onBeforeUnmount, watch } from "vue"
import { detectFrame, preloadLandmarkExtractor } from "@/lib/landmarkExtractor"
import type { FrameLandmarks } from "@/lib/landmarkExtractor"

const props = defineProps<{
  videoSrc?: string
}>()

const emit = defineEmits<{
  // Pending while the last images are analyzed.
  "recording-ready": [capture: Promise<Blob>]
}>()

const cameraVideo = ref<HTMLVideoElement | null>(null)
const sourceVideo = ref<HTMLVideoElement | null>(null)
const cameraActive = ref(false)
const isRecording = ref(false)
const errorMessage = ref("")
const aspectRatio = ref("1 / 1")
let stream: MediaStream | null = null

// The AI model expects MediaPipe landmarks, not raw video, and learned from 30fps videos.
// Every camera image is kept, and analyzed in the background while the recording goes on.
const CAMERA_FPS = 30
// Images waiting for their analysis stay in memory, so the recording has a maximum length.
const MAX_FRAMES = 10 * CAMERA_FPS
type CapturedFrame = { timestampMs: number; landmarks: Promise<FrameLandmarks> }
let capturedFrames: CapturedFrame[] = []
const frameCanvas = new OffscreenCanvas(1, 1)

function onSourceLoaded() {
  if (sourceVideo.value) {
    aspectRatio.value = `${sourceVideo.value.videoWidth} / ${sourceVideo.value.videoHeight}`
  }
}

// Changing the `src` attribute on an existing <video> element doesn't make the
// browser pick up the new source on its own — it needs an explicit reload.
watch(
  () => props.videoSrc,
  () => {
    sourceVideo.value?.load()
  },
  { flush: "post" },
)

async function activateCamera(): Promise<boolean> {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { frameRate: { ideal: CAMERA_FPS } },
    })
    if (cameraVideo.value) {
      cameraVideo.value.srcObject = stream
    }
    cameraActive.value = true
    errorMessage.value = ""
    // Warm up the landmarker now so the first recording isn't stalled
    // waiting for the WASM runtime + model to load.
    preloadLandmarkExtractor()
    return true
  } catch {
    errorMessage.value = "Accès à la caméra refusé"
    return false
  }
}

function cancelRecording() {
  isRecording.value = false
  capturedFrames = []
}

function stopCamera() {
  cancelRecording()
  stream?.getTracks().forEach((track) => track.stop())
  stream = null
  cameraActive.value = false
}

function captureFrame(timestampMs: number) {
  const video = cameraVideo.value
  const context = frameCanvas.getContext("2d")
  if (!isRecording.value || !video || !context) return
  if (capturedFrames.length === MAX_FRAMES) {
    errorMessage.value = "Durée maximale atteinte"
    return
  }
  video.requestVideoFrameCallback(captureFrame)

  frameCanvas.width = video.videoWidth
  frameCanvas.height = video.videoHeight
  context.drawImage(video, 0, 0)
  const landmarks = detectFrame(frameCanvas.transferToImageBitmap(), timestampMs)
  capturedFrames.push({ timestampMs, landmarks })
}

function startRecording() {
  if (!stream || isRecording.value) return
  capturedFrames = []
  errorMessage.value = ""
  isRecording.value = true
  cameraVideo.value?.requestVideoFrameCallback(captureFrame)
}

function stopRecording() {
  if (!isRecording.value) return
  isRecording.value = false
  errorMessage.value = ""

  if (capturedFrames.length < 2) {
    errorMessage.value = "Enregistrement trop court, réessaie"
    return
  }
  emit("recording-ready", buildCapture(capturedFrames))
}

async function buildCapture(captured: CapturedFrame[]): Promise<Blob> {
  const frames = await Promise.all(captured.map((frame) => frame.landmarks)).catch((error) => {
    console.error("Landmark extraction failed:", error)
    throw new Error("Impossible d'analyser l'enregistrement")
  })
  const durationMs = captured[captured.length - 1]!.timestampMs - captured[0]!.timestampMs
  const capture = {
    points: frames.map((frame) => frame.points),
    valid: frames.map((frame) => frame.valid),
    fps: ((frames.length - 1) * 1000) / durationMs,
  }
  return new Blob([JSON.stringify(capture)], { type: "application/json" })
}

onBeforeUnmount(stopCamera)

defineExpose({
  activateCamera,
  stopCamera,
  cancelRecording,
  startRecording,
  stopRecording,
  cameraActive,
  isRecording,
})
</script>
<style scoped>
.video-card {
  background-color: var(--color-lightgray);
  width: 80%;
  border-radius: 20px;
  overflow: hidden;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;

  .media {
    width: 100%;
    height: 100%;
    object-fit: cover;
    &.mirrored {
      transform: scaleX(-1);
    }
  }

  .camera-error {
    position: absolute;
    bottom: 12px;
    left: 12px;
    right: 12px;
    background-color: rgba(17, 0, 3, 0.7);
    color: white;
    font-size: 13px;
    text-align: center;
    padding: 6px 10px;
    border-radius: 10px;
  }

  .recording-indicator {
    position: absolute;
    top: 12px;
    right: 12px;
    background-color: rgba(17, 0, 3, 0.7);
    color: #ff4d4d;
    font-size: 12px;
    font-weight: bold;
    padding: 4px 8px;
    border-radius: 10px;
  }
}
</style>
