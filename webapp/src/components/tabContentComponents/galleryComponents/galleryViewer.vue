<template>
  <div id="viewer-modal" ref="viewerModal" uk-modal>
    <div v-if="selectedItem" id="viewer-modal-body" class="uk-modal-dialog uk-modal-body">
      <h2 id="viewer-modal-title" class="uk-modal-title">
        {{ selectedItem.name }}
        <button class="uk-modal-close uk-float-right" type="button">
          <span class="material-symbols-outlined">close</span>
        </button>
        <button class="uk-float-right" type="button" @click="goFullscreen">
          <span class="material-symbols-outlined">fullscreen</span>
        </button>
      </h2>

      <!-- Viewer -->
      <div v-if="hasViewer" id="viewer_container" class="viewer_container">
        <OpenSeadragonViewer
          id="openseadragon"
          ref="openseadragon"
          :src="imageSource"
          :z-stack="zStackSources"
          :brightness="brightness"
          :contrast="contrast"
          :saturation="saturation"
          @entering-fullscreen="enteringFullscreen = true"
        />
      </div>

      <!-- Controls -->
      <div v-if="hasViewer" class="viewer-controls">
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
import { mapState } from "pinia";
import { useSettingsStore } from "@/stores/settings.js";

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
    };
  },
  computed: {
    ...mapState(useSettingsStore, ["baseUri"]),
    imageSource() {
      const item = this.selectedItem;

      if (item?.card_type === "Scan" && item?.gallery_info?.dzi) {
        return `${this.baseUri}/data/${item.path}/${item.gallery_info.dzi}`;
      }
      if (item?.card_type === "Capture") {
        return {
          type: "image",
          url: `${this.baseUri}/data/${item.path}`,
        };
      }
      return null;
    },
    /**
     * Ordered list of DZI urls for each depth level of a z-stack stitch
     * (shallowest to deepest), or an empty array if this scan has no
     * z-stack stitch. See `ScanGalleryInfo.z_stack_dzis` in scan directories.
     */
    zStackSources() {
      const zStackDzis = this.selectedItem?.gallery_info?.z_stack_dzis;
      if (
        this.selectedItem?.card_type !== "Scan" ||
        !Array.isArray(zStackDzis) ||
        !zStackDzis.length
      ) {
        return [];
      }
      return zStackDzis.map(
        (filename) => `${this.baseUri}/data/${this.selectedItem.path}/images/${filename}`,
      );
    },
    // Whether there's anything at all to show - a main stitched dzi, or (for
    // z-stack scans with no main dzi, like `thick`) at least one z-stack level.
    hasViewer() {
      return Boolean(this.imageSource || this.zStackSources.length);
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

#viewer-modal-title {
  flex: 0 0 auto;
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

.viewer_container {
  flex: 1 1 auto;
  position: relative;
  overflow: hidden;
}

.reset-button {
  margin-top: 0.5rem;
}
</style>
