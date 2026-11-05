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
          <br />
          <span v-if="title">
            {{ currentFilename }}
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
            ref="openseadragon"
            :src="imageSource"
            :source-index="sourceIndex"
            :brightness="brightness"
            :contrast="contrast"
            :saturation="saturation"
            @entering-fullscreen="enteringFullscreen = true"
          />
        </div>

        <!-- Image navigation -->
        <ImageNavigation
          v-if="isDirectory"
          :current-image="currentImageNumber"
          :image-count="imageCount"
          :scroll-direction="selectedItem.viewer_data.scroll_direction"
          @change="currentImageNumber = $event"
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
import ImageNavigation from "./imageNavigation.vue";
import { formatDuration } from "@/js_utils/formatter.mjs";

export default {
  name: "GalleryModal",

  components: {
    OpenSeadragonViewer,
    ImageNavigation,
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
      imageSource: null,
      currentImageNumber: null,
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

    sourceIndex() {
      if (!this.isDirectory || this.currentImageNumber === null) {
        return null;
      }

      return this.currentImageNumber - 1;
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

    currentFilename() {
      const source = Array.isArray(this.imageSource)
        ? this.imageSource[this.sourceIndex ?? 0]
        : this.imageSource;

      const url = typeof source === "string" ? source : source?.url;

      return url ? decodeURIComponent(url.split("/").pop().split("?")[0]) : "";
    },
  },

  watch: {
    selectedItem: {
      deep: true,
      handler() {
        let item = this.selectedItem;

        if (!item?.viewer_data) {
          this.imageSource = null;
          this.currentImageNumber = null;
          return;
        }

        if (item.viewer_data.data_type === "Image") {
          this.currentImageNumber = null;

          this.imageSource = {
            type: "image",
            url: `${this.baseUri}/data/${item.viewer_data.path}`,
          };
        } else if (item.viewer_data.data_type === "DZI") {
          this.currentImageNumber = null;

          this.imageSource = `${this.baseUri}/data/${item.viewer_data.path}`;
        } else if (item.viewer_data.data_type === "Directory") {
          const items = item.viewer_data.items;

          if (!items || items.length === 0) {
            this.currentImageNumber = null;
            this.imageSource = null;
            return;
          }

          let startingIndex = item.viewer_data.starting_index;

          if (startingIndex === undefined || startingIndex === null) {
            startingIndex = 0;
          }

          startingIndex = Math.max(0, Math.min(startingIndex, items.length - 1));

          this.currentImageNumber = startingIndex + 1;

          this.imageSource = items.map((image) => {
            const relativePath = image.path.replace(/^\/+/, "");
            const url = `${this.baseUri}/data/${relativePath}`;

            return image.data_type === "DZI" ? url : { type: "image", url };
          });
        } else {
          this.currentImageNumber = null;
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
    resetFilters() {
      this.brightness = 1;
      this.contrast = 1;
      this.saturation = 1;
    },
  },
};
</script>

<style scoped>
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
  display: grid;
  grid-template-columns: minmax(0, 1fr) 40px;
  grid-template-rows: minmax(0, 1fr) auto auto;
  overflow: hidden;
}

.viewer-image {
  position: relative;
  grid-column: 1;
  grid-row: 1;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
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
