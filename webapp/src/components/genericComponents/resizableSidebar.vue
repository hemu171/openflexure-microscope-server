<template>
  <div class="layout">
    <div class="sidebar" :style="{ width: sidebarWidth + 'px' }">
      <div class="sidebar-content">
        <slot />
      </div>

      <div class="resize-handle" @mousedown="startResize" />
    </div>

    <div class="content">
      <slot name="content" />
    </div>
  </div>
</template>

<script>
export default {
  name: "ResizableSidebar",

  props: {
    storageKey: {
      type: String,
      default: "sidebarWidth",
    },

    defaultWidth: {
      type: Number,
      default: 160,
    },

    minWidth: {
      type: Number,
      default: 120,
    },

    maxWidth: {
      type: Number,
      default: 500,
    },
  },

  data() {
    return {
      sidebarWidth: Number(localStorage.getItem(this.storageKey)) || this.defaultWidth,

      resizing: false,
      startX: 0,
      startWidth: 0,
    };
  },

  watch: {
    sidebarWidth(width) {
      localStorage.setItem(this.storageKey, width);
    },
  },

  beforeUnmount() {
    this.stopResize();
  },

  methods: {
    startResize(e) {
      this.resizing = true;

      this.startX = e.clientX;
      this.startWidth = this.sidebarWidth;

      document.body.style.cursor = "col-resize";
      document.body.style.userSelect = "none";

      document.addEventListener("mousemove", this.resize);
      document.addEventListener("mouseup", this.stopResize);

      e.preventDefault();
    },

    resize(e) {
      if (!this.resizing) return;

      const delta = e.clientX - this.startX;

      this.sidebarWidth = Math.min(this.maxWidth, Math.max(this.minWidth, this.startWidth + delta));
    },

    stopResize() {
      this.resizing = false;

      document.body.style.cursor = "";
      document.body.style.userSelect = "";

      document.removeEventListener("mousemove", this.resize);
      document.removeEventListener("mouseup", this.stopResize);
    },
  },
};
</script>

<style scoped>
.layout {
  display: flex;
  height: 100%;
  width: 100%;
  overflow: hidden;
}

.sidebar {
  flex: 0 0 auto;
  height: 100%;
  box-sizing: border-box;
  position: relative;
  border-right: 1px solid rgba(180, 180, 180, 0.25);
  background-color: rgba(180, 180, 180, 0.03);
}

.sidebar-content {
  width: 100%;
  height: 100%;
  overflow: auto;
  box-sizing: border-box;
}

.content {
  flex: 1 1 auto;
  min-width: 0;
  height: 100%;
}

.resize-handle {
  position: absolute;
  top: 0;
  right: -3px;
  width: 6px;
  height: 100%;
  cursor: col-resize;
  z-index: 10;
}
</style>
