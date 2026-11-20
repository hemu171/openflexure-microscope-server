<template>
  <div class="image-navigation">
    <div class="image-navigation-controls">
      <button
        type="button"
        class="uk-button uk-button-default navigation-button"
        :disabled="isFirst"
        @click="previousImage"
      >
        <span class="material-symbols-outlined"> chevron_left </span>
      </button>

      <div class="image-position">
        <input
          v-model.number="imageNumber"
          class="image-number-input"
          type="number"
          min="1"
          :max="imageCount"
          @change="jumpToImage"
          @keyup.enter="jumpToImage"
        />

        <span> / {{ imageCount }} images </span>
      </div>

      <button
        type="button"
        class="uk-button uk-button-default navigation-button"
        :disabled="isLast"
        @click="nextImage"
      >
        <span class="material-symbols-outlined"> chevron_right </span>
      </button>
    </div>

    <!-- Vertical Z-stack slider -->
    <div class="image-slider-vertical">
      <input
        v-if="isVerticalScroll"
        id="image-index-vertical"
        v-model.number="imageNumber"
        type="range"
        min="1"
        :max="imageCount"
        step="1"
      />
    </div>

    <!-- Horizontal image slider for timelapse directories -->
    <div class="image-slider">
      <input
        v-if="!isVerticalScroll"
        id="image-index"
        v-model.number="imageNumber"
        type="range"
        min="1"
        :max="imageCount"
        step="1"
      />
    </div>
  </div>
</template>

<script>
export default {
  name: "ImageNavigation",

  props: {
    currentImage: {
      type: Number,
      default: 1,
    },

    imageCount: {
      type: Number,
      required: true,
    },

    scrollDirection: {
      type: String,
      default: "horizontal",
    },
  },

  emits: ["change"],

  computed: {
    imageNumber: {
      get() {
        return this.currentImage;
      },

      set(value) {
        this.$emit("change", this.clampImageNumber(value));
      },
    },

    isVerticalScroll() {
      return this.scrollDirection?.toLowerCase() === "vertical";
    },

    isFirst() {
      return this.currentImage <= 1;
    },

    isLast() {
      return this.currentImage >= this.imageCount;
    },
  },

  methods: {
    clampImageNumber(value) {
      // Keep the displayed number between 1 and the last image.
      const imageNumber = Number(value);
      const upperBoundedNumber = Math.min(imageNumber, this.imageCount);
      return Math.max(1, upperBoundedNumber);
    },

    jumpToImage() {
      this.$emit("change", this.clampImageNumber(this.imageNumber));
    },

    previousImage() {
      if (!this.isFirst) {
        this.$emit("change", this.currentImage - 1);
      }
    },

    nextImage() {
      if (!this.isLast) {
        this.$emit("change", this.currentImage + 1);
      }
    },
  },
};
</script>

<style scoped>
.image-navigation {
  display: contents;
}

.image-navigation-controls {
  grid-column: 1 / 3;
  grid-row: 2;
  width: 100%;
  box-sizing: border-box;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  padding: 4px 0;
}

.image-position {
  min-width: 160px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  font-weight: 500;
}

.image-number-input {
  width: 60px;
  margin-right: 0.25rem;
  box-sizing: border-box;
  text-align: center;
}

.navigation-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 36px;
  padding: 0;
}

.navigation-button .material-symbols-outlined {
  font-size: 1.8rem;
}

.image-slider-vertical {
  grid-column: 2;
  grid-row: 1;
  width: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  padding: 15px 8px;
}

.image-slider-vertical input[type="range"] {
  width: 20px;
  height: 80%;
  margin: 0;
  writing-mode: vertical-lr;
  direction: rtl;
}

.image-slider {
  grid-column: 1 / 3;
  grid-row: 3;
  width: 100%;
  display: flex;
  justify-content: center;
}

.image-slider input[type="range"] {
  width: min(700px, 80%);
}
</style>
