<template>
  <div id="viewer-modal" ref="viewerModal" uk-modal>
    <div v-if="selectedItem" id="viewer-modal-body" class="uk-modal-dialog uk-modal-body">
      <div id="viewer-modal-header">
        <h2 id="viewer-modal-title" class="uk-modal-title">
          {{ selectedItem.name }}
        </h2>

        <!-- Current image information -->
        <div class="scan-info">
          <span v-if="title">
            {{ title }}
          </span>

          <span v-if="isDirectory" class="image-count">
            {{ currentImageNumber }} / {{ imageCount }} images
          </span>
        </div>

        <!-- Fullscreen and close buttons -->
        <div class="viewer-header-buttons">
          <button class="uk-float-right" type="button" @click="goFullscreen">
            <span class="material-symbols-outlined">fullscreen</span>
          </button>

          <button class="uk-modal-close uk-float-right" type="button">
            <span class="material-symbols-outlined">close</span>
          </button>
        </div>
      </div>

      <!-- Viewer -->
      <div v-if="imageSource" id="viewer_container" class="viewer_container">
        <!-- Image viewer -->
        <div class="viewer-image">
          <OpenSeadragonViewer
            id="openseadragon"
            ref="openseadragon"
            :src="imageSource"
            :source-index="sourceIndex"
            :brightness="brightness"
            :contrast="contrast"
            :saturation="saturation"
            @entering-fullscreen="enteringFullscreen = true"
          />

          <!-- Image navigation -->
          <template v-if="isDirectory">
            <button
              class="image-navigation image-navigation-left"
              type="button"
              :disabled="isFirstImage"
              @click="previousImage"
            >
              <span class="material-symbols-outlined">chevron_left</span>
            </button>

            <button
              class="image-navigation image-navigation-right"
              type="button"
              :disabled="isLastImage"
              @click="nextImage"
            >
              <span class="material-symbols-outlined">chevron_right</span>
            </button>
          </template>
        </div>

        <!-- Vertical Z-stack slider -->
        <div v-if="isDirectory && isVerticalScroll" class="image-slider-vertical">
          <input
            id="image-index-vertical"
            v-model.number="sourceIndex"
            type="range"
            min="0"
            :max="sourceIndexMax"
            step="1"
            @input="updateSourceIndex"
          />
        </div>
      </div>

      <!-- Image position / navigation -->
      <div v-if="isDirectory" class="image-navigation-controls">
        <button
          type="button"
          class="uk-button uk-button-default navigation-button"
          :disabled="isFirstImage"
          @click="previousImage"
        >
          <span class="material-symbols-outlined">chevron_left</span>
        </button>

        <div class="image-position">
          <input
            v-model.number="currentImageNumberInput"
            class="image-number-input"
            type="number"
            min="1"
            :max="imageCount"
            @change="updateImageNumber"
          />
          / {{ imageCount }} images
        </div>

        <button
          type="button"
          class="uk-button uk-button-default navigation-button"
          :disabled="isLastImage"
          @click="nextImage"
        >
          <span class="material-symbols-outlined">chevron_right</span>
        </button>
      </div>

      <!-- Horizontal image slider for timelapse directories -->
      <div v-if="isDirectory && !isVerticalScroll" class="viewer-controls image-slider">
        <input
          id="image-index"
          v-model.number="sourceIndex"
          type="range"
          min="0"
          :max="sourceIndexMax"
          step="1"
          @input="updateSourceIndex"
        />
      </div>
      <!-- Controls -->
      <div v-if="imageSource" class="viewer-controls">
        <div class="controlsContainer">
          <label>
            Brightness
            <input v-model.number="brightness" type="range" min="0.2" max="1.8" step="0.01" />
          </label>
          <label>
            Contrast
            <input v-model.number="contrast" type="range" min="0.2" max="1.8" step="0.01" />
          </label>
          <label>
            Saturation
            <input v-model.number="saturation" type="range" min="0" max="2" step="0.01" />
          </label>
        </div>

        <button
          type="button"
          class="uk-button uk-button-default reset-button"
          @click="resetFilters"
        >
          Reset Filters
        </button>
      </div>
    </div>
  </div>
</template>

<script>
import UIkit from "uikit";
import OpenSeadragonViewer from "./openSeadragonViewer.vue";
import { formatDuration } from "@/js_utils/formatter.mjs";

export default {
  name: "GalleryModal",

  components: {
    OpenSeadragonViewer,
  },

  props: {
    selectedItem: {
      type: Object,
      default: null,
    },
  },

  data() {
    return {
      brightness: 1,
      contrast: 1,
      saturation: 1,
      enteringFullscreen: false,
      modalEl: null,
      beforeHideHandler: null,
      sourceIndex: null,
      imageSource: null,
      currentImageNumberInput: null,
    };
  },

  computed: {
    isDirectory() {
      return this.selectedItem?.viewer_data?.data_type === "Directory";
    },

    imageCount() {
      if (!this.isDirectory) {
        return 0;
      }

      return this.selectedItem.viewer_data.items.length;
    },

    currentImageNumber() {
      if (!this.isDirectory || this.sourceIndex === null) {
        return null;
      }

      return this.sourceIndex + 1;
    },

    scrollDirection() {
      if (!this.isDirectory) {
        return "horizontal";
      }

      return this.selectedItem.viewer_data.scroll ?? "horizontal";
    },

    isVerticalScroll() {
      return this.scrollDirection.toLowerCase() === "vertical";
    },

    isFirstImage() {
      return !this.isDirectory || this.sourceIndex <= 0;
    },

    isLastImage() {
      return !this.isDirectory || this.sourceIndex >= this.imageCount - 1;
    },

    sourceIndexMax() {
      if (!this.isDirectory) {
        return null;
      }

      return this.imageCount - 1;
    },

    title() {
      if (!this.selectedItem?.viewer_data) {
        return null;
      }

      if (!this.isDirectory) {
        return this.selectedItem.viewer_data.title;
      }

      const item = this.selectedItem.viewer_data.items[this.sourceIndex];

      return item?.title ?? null;
    },
  },

  watch: {
    selectedItem: {
      deep: true,

      handler() {
        let item = this.selectedItem;

        if (!item?.viewer_data) {
          this.sourceIndex = null;
          this.imageSource = null;
          this.currentImageNumberInput = null;
          return;
        }

        if (item.viewer_data.data_type === "Image") {
          this.sourceIndex = null;
          this.currentImageNumberInput = null;

          this.imageSource = {
            type: "image",
            url: `${this.baseUri}/data/${item.viewer_data.path}`,
          };
        } else if (item.viewer_data.data_type === "DZI") {
          this.sourceIndex = null;
          this.currentImageNumberInput = null;

          this.imageSource = `${this.baseUri}/data/${item.viewer_data.path}`;
        } else if (item.viewer_data.data_type === "Directory") {
          const items = item.viewer_data.items;

          if (!items || items.length === 0) {
            this.sourceIndex = null;
            this.currentImageNumberInput = null;
            this.imageSource = null;
            return;
          }

          let startingIndex = item.viewer_data.starting_index;

          if (startingIndex === undefined || startingIndex === null) {
            startingIndex = 0;
          }

          startingIndex = Math.max(0, Math.min(startingIndex, items.length - 1));

          this.sourceIndex = startingIndex;
          this.currentImageNumberInput = startingIndex + 1;

          this.imageSource = items.map((image) => ({
            type: "image",
            url: `${this.baseUri}/data/${image.path}`,
          }));
        } else {
          this.sourceIndex = null;
          this.currentImageNumberInput = null;
          this.imageSource = null;
        }
      },
    },
  },

  mounted() {
    this.modalEl = this.$refs.viewerModal;

    this.beforeHideHandler = (event) => {
      if (this.enteringFullscreen) {
        event.preventDefault();
        this.enteringFullscreen = false;
      }
    };

    this.modalEl.addEventListener("beforehide", this.beforeHideHandler);
  },

  beforeUnmount() {
    if (this.modalEl && this.beforeHideHandler) {
      this.modalEl.removeEventListener("beforehide", this.beforeHideHandler);
    }
  },

  methods: {
    formatDuration,

    show() {
      UIkit.modal(this.$refs.viewerModal).show();
    },

    hide() {
      UIkit.modal(this.$refs.viewerModal).hide();
    },

    goFullscreen() {
      this.$refs.openseadragon.openFullscreen();
    },

    updateSourceIndex() {
      if (!this.isDirectory || this.sourceIndex === null) {
        return;
      }

      this.sourceIndex = Math.max(0, Math.min(this.sourceIndex, this.sourceIndexMax));

      this.currentImageNumberInput = this.sourceIndex + 1;
    },

    updateImageNumber() {
      if (!this.isDirectory || this.currentImageNumberInput === null) {
        return;
      }

      const imageNumber = Math.max(1, Math.min(this.currentImageNumberInput, this.imageCount));

      this.currentImageNumberInput = imageNumber;
      this.sourceIndex = imageNumber - 1;
    },

    previousImage() {
      if (!this.isDirectory || this.isFirstImage) {
        return;
      }

      this.sourceIndex -= 1;
      this.currentImageNumberInput = this.sourceIndex + 1;
    },

    nextImage() {
      if (!this.isDirectory || this.isLastImage) {
        return;
      }

      this.sourceIndex += 1;
      this.currentImageNumberInput = this.sourceIndex + 1;
    },

    resetFilters() {
      this.brightness = 1;
      this.contrast = 1;
      this.saturation = 1;
    },
  },
};
</script>

<style scoped>
input[type="range"] {
  pointer-events: auto;
  z-index: 1001;
}

#viewer-modal {
  padding: 10px;
}

#viewer-modal-body {
  padding: 10px;
  width: 95%;
  height: 95%;
  display: flex;
  flex-direction: column;
}

#viewer-modal-header {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  margin-bottom: 0.5rem;
}

#viewer-modal-title {
  margin: 0;
  justify-self: start;
}

.scan-info {
  justify-self: center;
  font-size: 1.4rem;
  font-weight: normal;
  text-align: center;
}

.image-count {
  display: block;
  font-size: 1rem;
}

.viewer-header-buttons {
  justify-self: end;
  display: flex;
  gap: 0.5rem;
}

.viewer_container {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: row;
  overflow: hidden;
}

.viewer-image {
  position: relative;
  flex: 1 1 auto;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}

.image-navigation {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 15%;
  min-width: 60px;
  border: 0;
  padding: 0;
  margin: 0;
  background: transparent;
  color: white;
  opacity: 0;
  cursor: pointer;
  display: flex;
  align-items: center;
  z-index: 1002;
  transition: opacity 0.15s ease;
}

.image-navigation:disabled {
  cursor: default;
}

.image-navigation:hover:not(:disabled),
.image-navigation:focus-visible:not(:disabled) {
  opacity: 1;
  background: rgba(0, 0, 0, 0.15);
}

.image-navigation-left {
  left: 0;
  justify-content: flex-start;
  padding-left: 1rem;
}

.image-navigation-right {
  right: 0;
  justify-content: flex-end;
  padding-right: 1rem;
}

.image-navigation .material-symbols-outlined {
  font-size: 3rem;
  text-shadow: 0 1px 4px rgba(0, 0, 0, 0.8);
}

.image-slider-vertical {
  flex: 0 0 40px;
  width: 40px;
  height: 100%;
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

.image-navigation-controls {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  margin-top: 0.5rem;
}

.image-position {
  min-width: 160px;
  text-align: center;
  font-weight: 500;
}

.image-number-input {
  width: 60px;
  margin-right: 0.25rem;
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

.image-slider {
  width: 100%;
}

.image-slider input[type="range"] {
  width: min(700px, 80%);
}

.controlsContainer {
  display: flex;
  justify-content: center;
  gap: 1.5rem;
}

.viewer-controls {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  margin-top: 0.5rem;
}

.reset-button {
  margin-top: 0.5rem;
}
</style>
