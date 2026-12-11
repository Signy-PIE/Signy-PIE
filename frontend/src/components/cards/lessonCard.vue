<template>
  <div class="lesson-card" :class="{ selected }" @click="$emit('click')">
    <div class="card-text">
      <div class="label">Leçon {{ lesson.id }}</div>
      <div class="headline">
        {{ lesson.title }}
      </div>

      <div class="progress-track">
        <!-- TODO: replace this hardcoded progress with real lesson completion value -->
        <div class="progress-fill" />
      </div>
    </div>

    <button
      v-if="selected && lesson.status !== 'locked'"
      class="round-icon action-button"
      type="button"
      aria-label="Commencer la leçon"
      @click.stop="$emit('start')"
    >
      <svg class="play-icon" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M8.5 6 18.5 12 8.5 18Z" />
      </svg>
    </button>

    <div
      v-else-if="lesson.status === 'locked'"
      class="round-icon locked"
      role="img"
      aria-label="Leçon verrouillée"
    >
      <span class="lock-icon" />
    </div>

    <div v-else class="round-icon" aria-hidden="true">
      <svg class="play-icon" viewBox="0 0 24 24">
        <path d="M8.5 6 18.5 12 8.5 18Z" />
      </svg>
    </div>
  </div>
</template>
<script setup lang="ts">
import type { Lesson } from "@/types/lesson"

withDefaults(
  defineProps<{
    lesson: Lesson
    selected?: boolean
  }>(),
  {
    selected: false,
  },
)

defineEmits<{
  click: []
  start: []
}>()
</script>
<style scoped>
.lesson-card {
  width: 100%;
  padding: 18px 20px;
  border-radius: 20px;
  background-color: var(--color-babypurple);
  color: var(--color-black);
  cursor: pointer;
  font-family: var(--font-family);
  /* Text on the left, round icon on the right, centered on the whole card height */
  display: flex;
  align-items: center;
  gap: 16px;

  &.selected {
    background: var(--color-gradient-primary);
    color: white;
  }

  .card-text {
    flex: 1;
    min-width: 0;
  }

  .label {
    font-size: var(--font-size-body);
    font-weight: var(--font-weight-regular);
    opacity: 0.9;
    margin-bottom: 2px;
  }

  .headline {
    font-size: var(--font-size-h3);
    font-weight: var(--font-weight-bold);
  }

  /* 44px circle: big enough to see and to tap */
  .round-icon {
    width: 44px;
    height: 44px;
    flex-shrink: 0;
    display: grid;
    place-items: center;
    padding: 0;
    border: none;
    border-radius: 50%;
    background-color: var(--color-darkpurple);
    color: white;

    &.locked {
      background-color: rgba(42, 0, 107, 0.2);
    }
  }

  /* Play triangle drawn in SVG: sharp at any size, placed so it looks centered in the circle */
  .play-icon {
    width: 24px;
    height: 24px;
    fill: currentColor;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linejoin: round;
  }

  .lock-icon {
    width: 26px;
    height: 26px;
    background-color: var(--color-darkpurple);
    mask: url("@/assets/icons/lock.png") center / contain no-repeat;
  }

  /* Selected card: white button on the purple gradient */
  .action-button {
    background-color: white;
    color: var(--color-darkpurple);
    cursor: pointer;
    transition: transform 0.15s ease;
  }

  .action-button:active {
    transform: scale(0.92);
  }

  .action-button:focus-visible {
    outline: 3px solid white;
    outline-offset: 3px;
  }

  /* Progress bar folded on cards that are not selected, so their text stays centered;
     it opens smoothly when the card is selected */
  .progress-track {
    height: 0;
    margin-top: 0;
    opacity: 0;
    border-radius: 999px;
    background-color: rgba(255, 255, 255, 0.45);
    overflow: hidden;
    transition:
      height 0.2s ease,
      margin-top 0.2s ease,
      opacity 0.2s ease;
  }

  &.selected .progress-track {
    height: 6px;
    margin-top: 12px;
    opacity: 1;
  }

  .progress-fill {
    width: 20%;
    height: 100%;
    border-radius: 999px;
    background-color: white;
  }
}
</style>
