# IconButton

## Props

| Prop name | Description | Type    | Values | Default    |
| --------- | ----------- | ------- | ------ | ---------- |
| icon      |             | string  | -      | "sync_alt" |
| showLabel |             | boolean | -      | false      |
| label     |             | string  | -      | ""         |
| disabled  |             | boolean | -      | false      |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| click      |            |

---
# MiniMenu

## Props

| Prop name  | Description | Type    | Values | Default     |
| ---------- | ----------- | ------- | ------ | ----------- |
| icon       |             | string  | -      | "more_vert" |
| withButton |             | boolean | -      | false       |

## Slots

| Name    | Description | Bindings |
| ------- | ----------- | -------- |
| default |             |          |

---
# MiniStreamDisplay

## Props

| Prop name | Description | Type   | Values | Default |
| --------- | ----------- | ------ | ------ | ------- |
| streamId  |             | string | -      |         |

---
# MultiSelectDropdown

## Props

| Prop name  | Description | Type   | Values | Default  |
| ---------- | ----------- | ------ | ------ | -------- |
| modelValue |             | array  | -      | []       |
| options    |             | array  | -      | []       |
| title      |             | string | -      | "Filter" |

## Events

| Event name        | Properties | Description |
| ----------------- | ---------- | ----------- |
| update:modelValue |            |

---
# PaginateLinks

## Props

| Prop name   | Description | Type   | Values | Default |
| ----------- | ----------- | ------ | ------ | ------- |
| totalPages  |             | number | -      |         |
| currentPage |             | number | -      |         |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| changePage |            |

---
# ProgressBar

## Events

| Event name | Properties                                     | Description |
| ---------- | ---------------------------------------------- | ----------- |
| set-tab    | **&lt;anonymous1&gt;** `undefined` - undefined |

---
# SimpleAccordion

## Props

| Prop name | Description | Type   | Values | Default |
| --------- | ----------- | ------ | ------ | ------- |
| title     |             | string | -      |         |

## Slots

| Name    | Description | Bindings |
| ------- | ----------- | -------- |
| default |             |          |

---
# TabContent

## Props

| Prop name         | Description | Type    | Values | Default |
| ----------------- | ----------- | ------- | ------ | ------- |
| tabID             |             | string  | -      |         |
| currentTab        |             | string  | -      |         |
| requireConnection |             | boolean | -      |         |

## Slots

| Name    | Description | Bindings |
| ------- | ----------- | -------- |
| default |             |          |

---
# TabIcon

## Props

| Prop name         | Description | Type    | Values | Default   |
| ----------------- | ----------- | ------- | ------ | --------- |
| tabID             |             | string  | -      |           |
| title             |             | string  | -      | undefined |
| showTitle         |             | boolean | -      | true      |
| showTooltip       |             | boolean | -      | true      |
| currentTab        |             | string  | -      |           |
| clickCallback     |             | func    | -      | null      |
| requireConnection |             | boolean | -      |           |

## Events

| Event name | Properties                                     | Description |
| ---------- | ---------------------------------------------- | ----------- |
| set-tab    | **&lt;anonymous1&gt;** `undefined` - undefined |

## Slots

| Name    | Description | Bindings |
| ------- | ----------- | -------- |
| default |             |          |

---
# ToggleSwitch

## Props

| Prop name  | Description | Type    | Values | Default   |
| ---------- | ----------- | ------- | ------ | --------- |
| modelValue |             | boolean | -      |           |
| labelText  |             | string  | -      | undefined |
| falseLabel |             | string  | -      | undefined |
| trueLabel  |             | string  | -      | undefined |

## Events

| Event name        | Properties | Description |
| ----------------- | ---------- | ----------- |
| update:modelValue |            |

---
# ActionButton

## Props

| Prop name            | Description | Type          | Values | Default       |
| -------------------- | ----------- | ------------- | ------ | ------------- |
| action               |             | string        | -      |               |
| thing                |             | string        | -      |               |
| forceId              |             | string\|null  | -      | null          |
| forceUrl             |             | string\|null  | -      | null          |
| submitData           |             | object\|array | -      | () =&gt; ({}) |
| pollInterval         |             | number        | -      | 1             |
| submitLabel          |             | string        | -      | "Submit"      |
| cancelLabel          |             | string        | -      | "Cancel"      |
| canTerminate         |             | boolean       | -      | true          |
| requiresConfirmation |             | boolean       | -      | false         |
| confirmationMessage  |             | string        | -      | "Start task?" |
| buttonPrimary        |             | boolean       | -      | true          |
| submitOnEvent        |             | string        | -      | null          |
| modalProgress        |             | boolean       | -      | false         |
| isDisabled           |             | boolean       | -      | false         |
| isBroken             |             | boolean       | -      | false         |
| streamWithModal      |             | boolean       | -      | false         |

## Events

| Event name         | Properties                                     | Description |
| ------------------ | ---------------------------------------------- | ----------- |
| update:progress    |                                                |
| update:taskStarted |                                                |
| update:taskRunning |                                                |
| update:log         |                                                |
| update:taskStatus  |                                                |
| submit             |                                                |
| taskStarted        | **&lt;anonymous1&gt;** `undefined` - undefined |
| taskRunning        |                                                |
| response           |                                                |
| completed          |                                                |
| cancelled          |                                                |
| finished           |                                                |
| error              |                                                |

---
# ActionLogDisplay

## Props

| Prop name          | Description | Type    | Values | Default |
| ------------------ | ----------- | ------- | ------ | ------- |
| taskStatus         |             | string  | -      |         |
| log                |             | array   | -      |         |
| collapsedByDefault |             | boolean | -      | true    |

## Methods

### toggleLog

> Toggles the log visibility and scrolls to the bottom if opened.

### onMouseEnter

> Sets the userIsHovering state to true when the mouse enters the log area.

### onMouseLeave

> Sets the userIsHovering state to false when the mouse leaves the log area.

### scrollToBottom

> Scrolls the log container to the bottom unless the user is hovering over it.

---
# ActionProgressBar

## Props

| Prop name  | Description | Type    | Values | Default |
| ---------- | ----------- | ------- | ------ | ------- |
| progress   |             | number  | -      | null    |
| taskStatus |             | string  | -      |         |
| inButton   |             | boolean | -      | false   |

---
# ActionStatusModal

## Props

| Prop name     | Description | Type    | Values | Default |
| ------------- | ----------- | ------- | ------ | ------- |
| title         |             | string  | -      |         |
| log           |             | array   | -      |         |
| progress      |             | number  | -      | null    |
| canTerminate  |             | boolean | -      |         |
| taskRunning   |             | boolean | -      |         |
| taskStarted   |             | boolean | -      |         |
| taskStatus    |             | string  | -      |         |
| displayStream |             | boolean | -      | false   |

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| terminateTask |            |

---
# EndpointButton

## Props

| Prop name       | Description | Type    | Values | Default         |
| --------------- | ----------- | ------- | ------ | --------------- |
| buttonPrimary   |             | boolean | -      | true            |
| url             |             | string  | -      |                 |
| isDisabled      |             | boolean | -      | false           |
| destinationName |             | string  | -      | null            |
| buttonLabel     |             | string  | -      | "Download File" |

---
# InputFromSchema

## Props

| Prop name  | Description | Type    | Values | Default   |
| ---------- | ----------- | ------- | ------ | --------- |
| dataSchema |             | object  | -      |           |
| modelValue |             | null    | -      | undefined |
| label      |             | string  | -      | ""        |
| animate    |             | boolean | -      | null      |
| options    |             | object  | -      | null      |
| step       |             | number  | -      | null      |

## Events

| Event name     | Properties | Description |
| -------------- | ---------- | ----------- |
| requestUpdate  |            |
| sendValue      |            |
| animationShown |            |

---
# PropertyControl

## Props

| Prop name     | Description | Type    | Values | Default |
| ------------- | ----------- | ------- | ------ | ------- |
| label         |             | string  | -      | ""      |
| propertyName  |             | string  | -      |         |
| thingName     |             | string  | -      |         |
| readBack      |             | boolean | -      | false   |
| readBackDelay |             | number  | -      | 1000    |
| options       |             | object  | -      | null    |
| step          |             | number  | -      | null    |
| isBroken      |             | boolean | -      | false   |

---
# PropertyControlMenu

## Props

| Prop name | Description | Type    | Values | Default |
| --------- | ----------- | ------- | ------ | ------- |
| canReset  |             | boolean | -      | null    |

## Events

| Event name     | Properties | Description |
| -------------- | ---------- | ----------- |
| reset-default  |            |
| request-update |            |

---
# ServerSpecifiedActionButton

## Props

| Prop name  | Description | Type   | Values | Default |
| ---------- | ----------- | ------ | ------ | ------- |
| actionData |             | object | -      |         |

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| started       |            |
| response      |            |
| finished      |            |
| requestUpdate |            |

---
# ServerSpecifiedInterface

## Props

| Prop name | Description | Type  | Values | Default |
| --------- | ----------- | ----- | ------ | ------- |
| elements  |             | array | -      |         |

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| requestUpdate |            |

---
# ServerSpecifiedPropertyControl

## Props

| Prop name    | Description | Type   | Values | Default |
| ------------ | ----------- | ------ | ------ | ------- |
| propertyData |             | object | -      |         |

---
# CalibrationWizard

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| onClose    |            |

---
# CalibrationWizardTask

## Props

| Prop name   | Description | Type    | Values | Default |
| ----------- | ----------- | ------- | ------ | ------- |
| title       |             | string  | -      | null    |
| first       |             | boolean | -      |         |
| final       |             | boolean | -      |         |
| startOnLast |             | boolean | -      | false   |
| steps       |             | array   | -      |         |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| back       |            |
| next       |            |

---
# CameraMainCalibrationStep

## Events

| Event name         | Properties | Description |
| ------------------ | ---------- | ----------- |
| prevent-navigation |            |
| awaiting-user      |            |

---
# CameraCalibrationTask

## Props

| Prop name   | Description | Type    | Values | Default |
| ----------- | ----------- | ------- | ------ | ------- |
| first       |             | boolean | -      |         |
| final       |             | boolean | -      |         |
| startOnLast |             | boolean | -      | false   |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| next       |            |
| back       |            |

---
# CameraStageMappingTask

## Props

| Prop name   | Description | Type    | Values | Default |
| ----------- | ----------- | ------- | ------ | ------- |
| first       |             | boolean | -      |         |
| final       |             | boolean | -      |         |
| startOnLast |             | boolean | -      | false   |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| next       |            |
| back       |            |

---
# CSMMainCalibrationStep

## Events

| Event name         | Properties | Description |
| ------------------ | ---------- | ----------- |
| prevent-navigation |            |
| awaiting-user      |            |

---
# SingleStepTask

## Props

| Prop name     | Description | Type    | Values | Default |
| ------------- | ----------- | ------- | ------ | ------- |
| stepComponent |             | object  | -      |         |
| stepProps     |             | object  | -      | {}      |
| title         |             | string  | -      | null    |
| first         |             | boolean | -      |         |
| final         |             | boolean | -      |         |
| startOnLast   |             | boolean | -      | false   |

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| next       |            |
| back       |            |

---
# StepTemplateWithStream

## Slots

| Name         | Description | Bindings |
| ------------ | ----------- | -------- |
| default      |             |          |
| below-stream |             |          |

---
# ZMotorCalibrationTask

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| next       |            |
| back       |            |

---
# ZMotorDirectionStep

## Events

| Event name    | Properties | Description |
| ------------- | ---------- | ----------- |
| advance       |            |
| awaiting-user |            |

---
# ActionTab

## Props

| Prop name      | Description | Type         | Values | Default  |
| -------------- | ----------- | ------------ | ------ | -------- |
| action         |             | string       | -      |          |
| thing          |             | string       | -      |          |
| taskId         |             | string\|null | -      |          |
| taskUrl        |             | string\|null | -      |          |
| taskInfoTitle  |             | string       | -      | null     |
| taskInfoStream |             | boolean      | -      | false    |
| cancelLabel    |             | string       | -      | "Cancel" |

## Events

| Event name              | Properties                                     | Description |
| ----------------------- | ---------------------------------------------- | ----------- |
| completed               |                                                |
| finished                |                                                |
| closeTask               |                                                |
| actionStartedExternally | **&lt;anonymous1&gt;** `undefined` - undefined |

## Slots

| Name      | Description | Bindings |
| --------- | ----------- | -------- |
| controls  |             |          |
| task-info |             |          |
| default   |             |          |

---
# StageControlButtons

## Props

| Prop name         | Description | Type    | Values | Default |
| ----------------- | ----------- | ------- | ------ | ------- |
| showDpad          |             | boolean | -      | true    |
| showFocusControls |             | boolean | -      | true    |

---
# GalleryCard

## Props

| Prop name     | Description | Type    | Values | Default |
| ------------- | ----------- | ------- | ------ | ------- |
| itemData      |             | object  | -      |         |
| thumbnailOnly |             | boolean | -      | false   |

## Events

| Event name       | Properties | Description |
| ---------------- | ---------- | ----------- |
| viewer-requested |            |
| update-requested |            |

---
# GalleryModal

## Props

| Prop name    | Description | Type   | Values | Default |
| ------------ | ----------- | ------ | ------ | ------- |
| selectedItem |             | object | -      | null    |

---
# OpenSeadragonViewer

## Props

| Prop name  | Description | Type           | Values | Default |
| ---------- | ----------- | -------------- | ------ | ------- |
| src        |             | string\|object | -      |         |
| brightness |             | number         | -      |         |
| contrast   |             | number         | -      |         |
| saturation |             | number         | -      |         |

## Events

| Event name          | Properties | Description |
| ------------------- | ---------- | ----------- |
| entering-fullscreen |            |

---
# GalleryContent

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| scrollTop  |            |

---
# LoggingContent

## Events

| Event name | Properties | Description |
| ---------- | ---------- | ----------- |
| scrollTop  |            |

---
# CameraCalibrationSettings

## Props

| Prop name         | Description | Type    | Values | Default |
| ----------------- | ----------- | ------- | ------ | ------- |
| showExtraSettings |             | boolean | -      | true    |
| cameraUri         |             | string  | -      |         |

## Events

| Event name     | Properties | Description |
| -------------- | ---------- | ----------- |
| actionStarted  |            |
| actionFinished |            |

---
# CSMCalibrationSettings

## Props

| Prop name         | Description | Type    | Values | Default |
| ----------------- | ----------- | ------- | ------ | ------- |
| showExtraSettings |             | boolean | -      | true    |

## Events

| Event name          | Properties | Description |
| ------------------- | ---------- | ----------- |
| recalibrateResponse |            |

---
# ScanSettingsModal

## Props

| Prop name   | Description | Type   | Values | Default |
| ----------- | ----------- | ------ | ------ | ------- |
| scanDetails |             | object | -      | null    |

---
# StreamDisplay

## Props

| Prop name | Description | Type   | Values | Default |
| --------- | ----------- | ------ | ------ | ------- |
| streamId  |             | string | -      |         |

---
# MatrixDisplay

## Props

| Prop name     | Description | Type   | Values | Default |
| ------------- | ----------- | ------ | ------ | ------- |
| matrix        |             | array  | -      |         |
| bracketHeight |             | number | -      | 3       |

---
