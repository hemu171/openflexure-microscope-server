<template>
  <div ref="osdViewerContainer" class="osd-viewer-container uk-height-1-1">
    <div id="openseadragon" ref="osdContainer"></div>
  </div>
</template>

<script>
import OpenSeaDragon from "openseadragon";
import { useIntersectionObserver } from "@vueuse/core";

export default {
  name: "OpenSeadragonViewer",

  props: {
    src: {
      type: [String, Object, Array],
      required: true,
    },
    sourceIndex: {
      type: [Number, null],
      default: null,
    },
    brightness: {
      type: Number,
      required: true,
    },
    contrast: {
      type: Number,
      required: true,
    },
    saturation: {
      type: Number,
      required: true,
    },
  },

  emits: ["entering-fullscreen"],

  data: function () {
    return {
      osdViewer: null,
      isLoading: false,
      queuedIndex: null,
      usingExistingFullscreen: false,
    };
  },

  watch: {
    src() {
      if (this.osdViewer) {
        this.loadOpenSeaDragon();
      }
    },
    sourceIndex() {
      if (this.osdViewer && this.sourceIndex !== null) {
        this.requestNewImage(this.sourceIndex);
      }
    },
    brightness() {
      this.updateFilter();
    },
    contrast() {
      this.updateFilter();
    },
    saturation() {
      this.updateFilter();
    },
  },

  async mounted() {
    document.addEventListener("fullscreenchange", this.handleFullscreenChange);
    useIntersectionObserver(
      this.$refs.osdViewerContainer,
      ([{ isIntersecting }]) => {
        this.visibilityChanged(isIntersecting);
      },
      { threshold: 0.0, rootMargin: "500px" },
    );
  },

  beforeUnmount() {
    document.removeEventListener("fullscreenchange", this.handleFullscreenChange);
    // Remove global signal listener to perform a gallery refresh
    if (this.osdViewer) {
      this.osdViewer.setFullPage(false);
      this.osdViewer.destroy();
      this.osdViewer = null;
    }
  },

  methods: {
    handleFullscreenChange() {
      // Check if the viewer was using an existing fullscreen
      if (this.usingExistingFullscreen && !document.fullscreenElement) {
        this.osdViewer?.setFullPage(false);
        this.usingExistingFullscreen = false;
      }
    },
    visibilityChanged(isVisible) {
      // adding this check to avoid error when the viewer is not yet initialized.
      if (isVisible) {
        if (!this.osdViewer && this.src) {
          this.loadOpenSeaDragon();
        }
      } else {
        // Don't destroy if viewer is in fullscreen
        if (this.osdViewer && !this.osdViewer.isFullPage()) {
          this.osdViewer.destroy();
          this.osdViewer = null;
        }
      }
    },

    async loadOpenSeaDragon() {
      if (this.osdViewer) {
        this.osdViewer.destroy();
        this.osdViewer = null;
      }
      await this.$nextTick();

      if (this.$refs.osdContainer) {
        this.$refs.osdContainer.innerHTML = "";
      }

      const tileSource = Array.isArray(this.src) ? this.src[this.sourceIndex ?? 0] : this.src;

      this.osdViewer = OpenSeaDragon({
        element: this.$refs.osdContainer,
        crossOriginPolicy: "Anonymous",
        drawer: "auto",
        preserveViewport: false,
        buildPyramid: false,
        tileSources: tileSource,
        showNavigationControl: false,
        maxZoomPixelRatio: 4, // how far you can zoom in, as a ratio of pixel size
        zoomPerScroll: 1.5, // how much to zoom in per scroll wheel
        animationTime: 0.75, // speed up the animation time to make moving less floaty
        gestureSettingsMouse: {
          clickToZoom: false,
        },
        imageLoaderLimit: 4,
        maxImageCacheCount: 100,
        timeout: 30000,
      });
      // This detects if the OSD API has Context Recovery and enables it
      if (
        this.osdViewer.drawer &&
        typeof this.osdViewer.drawer.setContextRecoveryEnabled === "function"
      ) {
        this.osdViewer.drawer.setContextRecoveryEnabled(true);
      }

      this.updateFilter();
    },
    /**
     * Change the tile source image, this will queue if another source is loading.
     */
    async requestNewImage(index) {
      // if Something is already loading queue this request (overwriting anything queued)
      if (this.isLoading) {
        this.queuedIndex = index;
        // exit the current `request_new_image` will apply this index
        return;
      }

      this.isLoading = true;

      try {
        // First load the set index
        let nextIndex = index;

        // Load until there isn't a queued index
        while (nextIndex !== null) {
          await this.loadImage(nextIndex);

          // The next index is anything that was queued.
          nextIndex = this.queuedIndex;
          this.queuedIndex = null;
        }
      } finally {
        this.isLoading = false;
      }
    },
    /**
     * Load a new image from the sequence of tiles.
     */
    async loadImage(index) {
      const viewer = this.osdViewer;

      const oldItem = viewer.world.getItemCount()
        ? viewer.world.getItemAt(viewer.world.getItemCount() - 1)
        : null;

      viewer.addTiledImage({
        tileSource: this.src[index],
        opacity: 0,
        success: ({ item }) => {
          // Preserve exact camera position
          const center = viewer.viewport.getCenter();
          const zoom = viewer.viewport.getZoom();

          viewer.viewport.zoomTo(zoom, null, true);
          viewer.viewport.panTo(center, true);

          // Smooth swap
          let opacity = 0;

          const fade = setInterval(() => {
            opacity += 0.15;
            item.setOpacity(Math.min(opacity, 1));

            if (opacity >= 1) {
              clearInterval(fade);

              if (oldItem) {
                viewer.world.removeItem(oldItem);
              }
            }
          }, 30);
        },
        error: (error) => {
          console.error("Failed to load image.", error);
        },
      });
    },
    updateFilter() {
      const viewerEl = this.$refs.osdContainer;
      if (viewerEl) {
        viewerEl.style.filter = `
          brightness(${this.brightness})
          contrast(${this.contrast})
          saturate(${this.saturation})
        `;
      }
    },
    openFullscreen() {
      if (this.osdViewer) {
        // Alert the modal we are about to enter fullscreen so it can prevent closing.
        this.$emit("entering-fullscreen");
        // Wait a bit for DOM to resize
        this.$nextTick(() => {
          if (document.fullscreenElement) {
            this.usingExistingFullscreen = true;
            this.osdViewer.setFullPage(true);
          } else {
            this.osdViewer.setFullScreen(true);
          }
        });
      }
    },
  },
};
</script>

<style lang="less" scoped>
#openseadragon {
  width: 100%;
  height: 100%;
  background-color: black;
  z-index: 1;
}
</style>
