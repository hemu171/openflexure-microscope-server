<template>
  <div ref="osdViewerContainer" class="osd-viewer-container uk-height-1-1">
    <div id="openseadragon" ref="osdContainer"></div>
    <div v-if="hasZStack" class="z-scroll" @wheel.prevent="onWheel">
      <span class="z-scroll-label">{{ currentZIndex + 1 }}/{{ zStack.length }}</span>
      <div class="z-scroll-track">
        <input
          type="range"
          class="z-scroll-slider"
          min="0"
          :max="zStack.length - 1"
          step="1"
          :value="currentZIndex"
          @input="onSliderInput"
        />
      </div>
    </div>
  </div>
</template>

<script>
import OpenSeaDragon from "openseadragon";
import { useIntersectionObserver } from "@vueuse/core";

export default {
  name: "OpenSeadragonViewer",

  props: {
    src: {
      type: [String, Object],
      default: null,
    },
    // Optional ordered list of tile sources (DZI urls or OSD tileSource
    // objects) representing the same field of view at different focus
    // depths, e.g. the z-stack DZIs produced alongside the main stitch.
    // Leave empty/omitted for scans with no z-stack. If there's no `src`
    // either (e.g. a z-stack-only scan with no main dzi), at least one of
    // `src`/`zStack` must be provided.
    zStack: {
      type: Array,
      default: () => [],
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
      // Open part-way through the stack (the sharpest focus is typically
      // somewhere in the middle) rather than at the shallowest depth.
      currentZIndex: this.defaultZIndex(this.zStack),
      // True while a new depth level's tiles are loading in the background,
      // ahead of a crossfade - see `beginZLevelSwitch`.
      zLevelSwitching: false,
      // If the user scrubs again while a switch is still loading, the index
      // they most recently asked for. Picked up once the in-flight switch
      // finishes, so fast scrubbing jumps straight to the latest position
      // instead of stepping through every level in between.
      pendingZIndex: null,
    };
  },

  computed: {
    hasZStack() {
      return this.zStack.length > 1;
    },
    // True if there's anything at all to show - either a main src, or a
    // z-stack. A z-stack-only scan (no main dzi) has no src.
    hasViewableSource() {
      return Boolean(this.src) || this.zStack.length > 0;
    },
    // The list of sources actually being viewed - the z-stack if there is
    // one, otherwise just the single main src.
    activeSources() {
      return this.hasZStack ? this.zStack : [this.src];
    },
    currentSource() {
      return this.activeSources[this.currentZIndex] ?? this.activeSources[0];
    },
  },

  watch: {
    // A genuinely new scan has been passed in - reset to the start of its
    // stack (if any) and do a full reload.
    src() {
      this.currentZIndex = this.defaultZIndex(this.zStack);
      if (this.osdViewer) {
        this.loadOpenSeaDragon();
      }
    },
    zStack() {
      this.currentZIndex = this.defaultZIndex(this.zStack);
      if (this.osdViewer) {
        this.loadOpenSeaDragon();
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
    useIntersectionObserver(
      this.$refs.osdViewerContainer,
      ([{ isIntersecting }]) => {
        this.visibilityChanged(isIntersecting);
      },
      { threshold: 0.0, rootMargin: "500px" },
    );
  },

  beforeUnmount() {
    // Remove global signal listener to perform a gallery refresh
    if (this.osdViewer) {
      this.osdViewer.destroy();
      this.osdViewer = null;
    }
  },

  methods: {
    visibilityChanged(isVisible) {
      console.log(`[z-stack] visibilityChanged(${isVisible}), hasViewableSource=${this.hasViewableSource}`);
      // adding this check to avoid error when the viewer is not yet initialized.
      if (isVisible) {
        if (!this.osdViewer && this.hasViewableSource) {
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

    // The default depth to open a z-stack at: roughly the middle, since
    // that's usually closer to the sharpest focus than either extreme.
    // Falls back to index 0 for a plain (non-z-stack) src.
    defaultZIndex(zStack) {
      return zStack.length > 1 ? Math.floor(zStack.length / 2) : 0;
    },

    async loadOpenSeaDragon() {
      console.log(
        `[z-stack] loadOpenSeaDragon: (re)building viewer, currentZIndex=${this.currentZIndex}, ` +
          `hasZStack=${this.hasZStack}`,
      );
      if (this.osdViewer) {
        this.osdViewer.destroy();
        this.osdViewer = null;
      }
      await this.$nextTick();

      this.osdViewer = OpenSeaDragon({
        element: this.$refs.osdContainer,
        crossOriginPolicy: "Anonymous",
        drawer: "auto",
        preserveViewport: true,
        buildPyramid: false,
        tileSources: this.currentSource,
        showNavigationControl: false,
        maxZoomPixelRatio: 2,
        gestureSettingsMouse: {
          clickToZoom: false,
        },
        imageLoaderLimit: 2,
        maxImageCacheCount: 100,
        timeout: 30000,
      });

      this.updateFilter();
    },

    // Switch to a different depth in the z-stack.
    switchZLevel(index) {
      if (!this.osdViewer) return;
      const nextIndex = Math.min(Math.max(index, 0), this.activeSources.length - 1);
      if (nextIndex === this.currentZIndex) {
        console.log(`[z-stack] switchZLevel(${index}): already at this level, ignoring`);
        return;
      }

      if (this.zLevelSwitching) {
        console.log(
          `[z-stack] switchZLevel(${index}): a switch is already in flight, ` +
            `queueing as pending (was pending=${this.pendingZIndex})`,
        );
        this.pendingZIndex = nextIndex;
        return;
      }

      this.beginZLevelSwitch(nextIndex);
    },

    beginZLevelSwitch(index) {
      const viewer = this.osdViewer;
      const oldItem = viewer.world.getItemCount()
        ? viewer.world.getItemAt(viewer.world.getItemCount() - 1)
        : null;


      this.zLevelSwitching = true;
      this.currentZIndex = index;

      viewer.addTiledImage({
        tileSource: this.activeSources[index],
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

              this.zLevelSwitching = false;

              if (this.pendingZIndex !== null && this.pendingZIndex !== this.currentZIndex) {
                const next = this.pendingZIndex;
                this.pendingZIndex = null;
                this.beginZLevelSwitch(next);
              }
            }
          }, 30);
        },

        error(error) {
          console.error("[z-stack] failed loading DZI", error);
        },
      });
    },

    onSliderInput(event) {
      this.switchZLevel(Number(event.target.value));
    },

    onWheel(event) {
      // Scroll down/right moves deeper into the stack, up/left moves back out
      const direction = event.deltaY > 0 ? 1 : -1;
      this.switchZLevel(this.currentZIndex + direction);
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
          this.osdViewer.setFullScreen(true);
        });
      }
    },
  },
};
</script>

<style lang="less" scoped>
.osd-viewer-container {
  position: relative;
}

#openseadragon {
  width: 100%;
  height: 100%;
  background-color: black;
  z-index: 1;
}

.z-scroll {
  position: absolute;
  top: 50%;
  right: 12px;
  transform: translateY(-50%);
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 8px 4px;
  background: rgba(0, 0, 0, 0.45);
  border-radius: 6px;
  color: white;
}

.z-scroll-label {
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  user-select: none;
}

.z-scroll-track {
  // Fixed box that the rotated slider sits inside, so its visual footprint
  // (after rotation) is a slim vertical strip regardless of browser support
  // for `writing-mode` on range inputs.
  width: 24px;
  height: 140px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.z-scroll-slider {
  width: 140px;
  transform: rotate(270deg);
  cursor: pointer;
  accent-color: #1e87f0;
}
</style>
