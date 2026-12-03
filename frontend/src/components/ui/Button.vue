<template>
  <button
    :type="type"
    :class="[
      'btn',
      variant === 'primary' ? 'btn-primary' : variant === 'outline' ? 'btn-outline' : 'btn-text',
      size === 'sm' ? 'btn-sm' : size === 'lg' ? 'btn-lg' : 'btn-md',
      disabled || loading ? 'btn-disabled' : '',
      fullWidth ? 'btn-full' : '',
    ]"
    :disabled="disabled || loading"
    @click="$emit('click', $event)"
  >
    <span v-if="$slots.icon && !loading" class="btn-icon"><slot name="icon" /></span>
    <span v-if="loading" class="btn-loading">⟳</span>
    <slot />
  </button>
</template>

<script setup>
defineProps({
  variant: { type: String, default: 'primary' }, // primary | outline | text
  size: { type: String, default: 'md' }, // sm | md | lg
  type: { type: String, default: 'button' }, // button | submit | reset
  disabled: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  fullWidth: { type: Boolean, default: false },
})
</script>

<style scoped>
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 10px 16px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  transition: all 0.2s;
}

.btn:not(.btn-disabled):hover {
  opacity: 0.9;
}

.btn:not(.btn-disabled):active {
  transform: scale(0.98);
}

.btn-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-icon {
  font-size: 16px;
}

.btn-loading {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* Variants */
.btn-primary {
  background: #0071e3;
  color: #fff;
}

.btn-primary:hover {
  background: #0077ed;
}

.btn-outline {
  background: transparent;
  color: #0071e3;
  border: 1px solid #0071e3;
}

.btn-text {
  background: transparent;
  color: #0071e3;
  padding: 6px 12px;
}

/* Sizes */
.btn-sm { padding: 6px 12px; font-size: 12px; }
.btn-md { padding: 10px 16px; font-size: 14px; }
.btn-lg { padding: 14px 20px; font-size: 16px; }

.btn-full { width: 100%; }
</style>
