<template>
  <div ref="galleryDisplay" class="galleryDisplay uk-padding uk-padding-remove-top">
    <!-- Gallery nav bar -->
    <nav class="gallery-navbar uk-navbar-container uk-navbar-transparent" uk-navbar="mode: click">
      <div class="uk-navbar-left">
        <!-- Gallery Filter Dropdown -->
        <div>
          <select v-model="galleryMode" class="uk-select uk-width-1-1 scan-list-button">
            <option value="all">All</option>
            <option value="scans">Scans</option>
            <option value="timelapses">Timelapses</option>
          </select>
        </div>
      </div>
      <!-- Right side buttons -->
      <div class="uk-navbar-right">
        <div class="uk-grid">
          <div class="scan-list-button">
            <action-button
              v-if="galleryMode == 'scans'"
              class="uk-width-1-1"
              thing="smart_scan"
              action="stitch_all_scans"
              submit-label="Stitch All Remaining"
              :can-terminate="true"
              :button-primary="false"
              :modal-progress="true"
              :requires-confirmation="true"
              :confirmation-message="'<h3>Stitch all unstitched scans?</h3><br>Depending on the number and size of scans, this may be slow, and your microscope should not be used during the stitching.'"
              @error="modalError"
            />
          </div>
          <div>
            <button
              class="uk-button uk-button-default uk-width-1-1 scan-list-button"
              type="button"
              @click="deleteAllScans()"
            >
              {{ deleteButtonLabel }}
            </button>
          </div>
          <div>
            <button
              class="uk-button uk-button-default uk-width-1-1 scan-list-button"
              type="button"
              @click="updateGallery"
            >
              Refresh
            </button>
          </div>
        </div>
      </div>
    </nav>

    <!-- Viewer Modal -->
    <ScanViewerModal
      ref="scanViewer"
      :selected-scan="selectedScan"
      :base-uri="$store.getters.baseUri"
    />

    <!-- Gallery -->
    <div
      v-if="$store.getters.ready"
      class="uk-padding-remove-top"
      uk-lightbox="toggle: .lightbox-link"
    >
      <!-- Gallery capture cards -->
      <div class="gallery-grid uk-grid-match" uk-grid>
        <div v-if="galleryEmpty">
          <h2>No items available</h2>
          <p>There are no {{ galleryMode === "all" ? "items" : galleryMode }} available to show.</p>
        </div>

        <!-- Gallery Items -->
        <div v-for="item in paginatedGalleryItems" :key="item.id">
          <scan-card
            v-if="item.type === 'scan'"
            :scan-data="item"
            :scans-uri="scansUri"
            :ongoing="isOngoing(item.name)"
            @viewer-requested="showItem"
            @update-requested="updateGallery"
          />

          <timelapse-card
            v-else-if="item.type === 'timelapse'"
            :timelapse-data="item"
            :timelapses-uri="timelapsesUri"
            @update-requested="updateGallery"
          />

          <timelapse-card
            v-else
            :timelapse-data="item"
            :timelapses-uri="videoUri"
            @update-requested="updateGallery"
          />
        </div>
      </div>
    </div>
    <PaginateLinks
      :total-pages="totalPages"
      :current-page="currentPage"
      @change-page="changePage"
    />
  </div>
</template>

<script>
import axios from "axios";
import PaginateLinks from "@/components/genericComponents/paginateLinks.vue";
import actionButton from "../labThingsComponents/actionButton.vue";
import scanCard from "./scanListComponents/scanCard.vue";
import ScanViewerModal from "./scanListComponents/scanViewer.vue";
import timelapseCard from "./scanListComponents/timelapseCard.vue";
import { eventBus } from "../../eventBus.js";
import { useIntersectionObserver } from "@vueuse/core";

// Export main app
export default {
  name: "GalleryContent",
  components: {
    actionButton,
    scanCard,
    ScanViewerModal,
    PaginateLinks,
    timelapseCard,
  },

  emits: ["scrollTop"],

  data() {
    return {
      scans: [],
      timelapses: [],
      videos: [],
      ongoing: null,
      selectedScan: null,
      galleryMode: "all",
      currentPage: 1,
      itemsPerPage: 18,
    };
  },

  computed: {
    scansUri() {
      return this.thingPropertyUrl("smart_scan", "scans");
    },
    timelapsesUri() {
      return this.thingPropertyUrl("timelapse", "timelapses");
    },
    videoUri() {
      return this.thingPropertyUrl("video_recorder", "videos");
    },
    galleryItems() {
      if (this.galleryMode === "scans") {
        return this.scans;
      }
      if (this.galleryMode === "timelapses") {
        return this.timelapses;
      }
      // "all"
      return [...this.scans, ...this.timelapses, ...this.videos].sort((a, b) => b.modified - a.modified);
    },
    galleryEmpty() {
      return this.galleryItems.length === 0;
    },
    selectedScanDZI() {
      if (this.selectedScan && this.selectedScan.dzi != "") {
        return `${this.$store.getters.baseUri}/data/smart_scan/${this.selectedScan.name}/images/${this.selectedScan.dzi}`;
      } else {
        return null;
      }
    },
    totalPages() {
      return Math.ceil(this.galleryItems.length / this.itemsPerPage);
    },
    paginatedGalleryItems() {
      const start = (this.currentPage - 1) * this.itemsPerPage;
      return this.galleryItems.slice(start, start + this.itemsPerPage);
    },
    deleteButtonLabel() {
      if (this.galleryMode === "scans") return "Delete All Scans";
      if (this.galleryMode === "timelapses") return "Delete All Timelapses";
      return "Delete All Data";
    },
  },

  async mounted() {
    useIntersectionObserver(
      this.$refs.galleryDisplay,
      ([{ isIntersecting }]) => {
        this.visibilityChanged(isIntersecting);
      },
      {
        threshold: 0.0, // Adjust as needed
      },
    );
    // Update on mount (does nothing if not connected)
    await this.updateGallery();
    // A global signal listener to perform a gallery refresh
    eventBus.on("globalUpdateScans", () => {
      this.updateGallery();
    });
    eventBus.on("modalClosed", () => {
      // Handle the modal closed event here
      this.updateGallery();
    });
  },

  created: function () {
    // Watch for host 'ready', then update status
    this.unwatchStoreFunction = this.$store.watch(
      (state, getters) => {
        return getters.ready;
      },
      (ready) => {
        if (ready) {
          // If the connection is now ready, update capture list
          this.updateGallery();
        } else {
          // If the connection is now disconnected, empty capture list
          this.captures = {};
        }
      },
    );
  },

  beforeUnmount() {
    // Remove global signal listener to perform a gallery refresh
    eventBus.off("globalUpdateScans", this.updateGallery);
    // Then we call that function here to unwatch
    if (this.unwatchStoreFunction) {
      this.unwatchStoreFunction();
      this.unwatchStoreFunction = null;
    }
    eventBus.off("modalClosed", this.updateGallery); // Clean up event listener
  },

  methods: {
    visibilityChanged(isVisible) {
      if (isVisible) this.updateGallery();
    },

    async updateGallery() {
      try {
        // Fetch scans
        const scansInfo = await this.readThingProperty("smart_scan", "scans");
        const scans = scansInfo.scans || [];
        this.ongoing = scansInfo.ongoing;
        scans.forEach((scan) => {
          scan.type = "scan";
          scan.can_stitch = !scan.stitch_available && scan.number_of_images > 3;
        });
        scans.sort((a, b) => b.modified - a.modified);
        this.scans = scans;

        const timelapseInfo = await this.readThingProperty("timelapse", "timelapses");
        const timelapses = timelapseInfo.timelapses || [];
        timelapses.forEach((tl, index) => {
          tl.type = "timelapse";
          tl.id = tl.name || `timelapse_${index}`;
        });
        timelapses.sort((a, b) => b.modified - a.modified);
        this.timelapses = timelapses;
        this.ongoing = timelapseInfo.ongoing;
        const videoInfo = await this.readThingProperty("video_recorder", "videos");
        const videos = videoInfo.videos || [];
        videos.forEach((tl, index) => {
          tl.type = "video";
          tl.id = tl.name || `video_${index}`;
        });
        videos.sort((a, b) => b.modified - a.modified);
        this.videos = videos;
        this.ongoing = timelapseInfo.ongoing;
      } catch (err) {
        console.error("Failed to update gallery", err);
        this.scans = [];
        this.timelapses = [];
        this.videos = [];
      }
    },
    isOngoing(name) {
      return name === this.ongoing;
    },
    async deleteAllScans() {
      try {
        let message;
        let deletePromises = [];

        if (this.galleryMode === "scans") {
          message =
            "Are you sure you want to delete all scans from the microscope? <b>This is irreversible</b>!";
          deletePromises.push(axios.delete(this.scansUri));
        } else if (this.galleryMode === "timelapses") {
          message =
            "Are you sure you want to delete all timelapses from the microscope? <b>This is irreversible</b>!";
          deletePromises.push(axios.delete(this.timelapsesUri));
        } else if (this.galleryMode === "all") {
          message =
            "Are you sure you want to delete all scans and timelapses from the microscope? <b>This is irreversible</b>!";
          deletePromises.push(axios.delete(this.scansUri));
          deletePromises.push(axios.delete(this.timelapsesUri));
        }

        // Confirm deletion with user
        await this.modalConfirm(message);

        // Execute deletion
        await Promise.all(deletePromises);

        // Refresh gallery
        await this.updateGallery();

        // Notify user
        this.modalNotify("Deleted selected items.");
      } catch (e) {
        if (e) this.modalError(e);
      }
    },
    showItem(item) {
      if (item.type == "scan" && item.dzi) {
        this.selectedScan = item;
        this.$refs.scanViewer.show();
      } else {
        this.modalError("Scan not stitched for viewing in webapp, please download or stitch");
      }
    },
    changePage(page) {
      if (page >= 1 && page <= this.totalPages && page !== this.currentPage) {
        this.$emit("scrollTop");
        this.currentPage = page;
      }
    },
  },
};
</script>

<style lang="less" scoped>
.gallery-navbar {
  border-width: 0 0 1px 0;
  border-style: solid;
  border-color: rgba(180, 180, 180, 0.25);
}

.gallery-navbar,
.gallery-folder-heading {
  margin-bottom: 30px;
}

.scan-list-button {
  margin-top: 5px;
  margin-bottom: 2px;
}
</style>
