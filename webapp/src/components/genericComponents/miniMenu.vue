<template>
  <div ref="mini-menu" class="mini-menu">
    <a class="icon" @click.prevent="isOpen = !isOpen">
      <span class="material-symbols-outlined"> more_vert </span>
    </a>
    <div v-if="isOpen" class="dropdown-menu ofm-close-pars ofm-opaque-element">
      <slot :close="close"></slot>
    </div>
  </div>
</template>

<script>
export default {
  name: "MiniMenu",

  props: {},

  data() {
    return {
      isOpen: false,
    };
  },

  mounted() {
    window.addEventListener("click", this.handleClickOutside);
  },

  beforeUnmount() {
    window.removeEventListener("click", this.handleClickOutside);
  },

  methods: {
    handleClickOutside(event) {
      if (!this.$refs["mini-menu"].contains(event.target)) {
        this.isOpen = false;
      }
    },
    close() {
      this.isOpen = false;
    },
  },
};
</script>

<style lang="less" scoped>
@import url("../../assets/less/variables.less");

.mini-menu {
  position: relative;
}

.dropdown-menu {
  position: absolute;
  top: 25px;
  right: 0;
  border: 1px solid #ccc;
  border-radius: 4px;
  max-height: 250px;
  width: 200px;
  overflow-y: auto;
  z-index: 1000;
  padding-top: 5px;
}

.icon {
  user-select: none;
  color: #888;
}

.icon:hover {
  color: #c5247f;
}
</style>
