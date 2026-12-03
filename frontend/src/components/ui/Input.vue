<template>
  <div class="input-wrapper">
    <label v-if="label" class="input-label">{{ label }}</label>
    <input
      ref="inputRef"
      :class="[
        'input',
        error ? 'input-error' : '',
        size === 'sm' ? 'input-sm' : size === 'lg' ? 'input-lg' : 'input-md',
      ]"
      :type="type"
      :placeholder="placeholder"
      :value="modelValue"
      :disabled="disabled"
      :required="required"
      :min="min"
      :max="max"
      :step="step"
      :autocomplete="autocomplete"
      @input="handleInput"
      @blur="$emit('blur', $event)"
      @focus="$emit('focus', $event)"
    />
    <span v-if="error" class="input-error-text">{{ error }}</span>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({
  modelValue: { type: [String, Number], default: '' },
  label: { type: String, default: '' },
  type: { type: String, default: 'text' },
  placeholder: { type: String, default: '' },
  error: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  required: { type: Boolean, default: false },
  size: { type: String, default: 'md' }, // sm | md | lg
  min: { type: [String, Number], default: undefined },
  max: { type: [String, Number], default: undefined },
  step: { type: [String, Number], default: undefined },
  autocomplete: { type: String, default: undefined },
})

const emit = defineEmits(['update:modelValue', 'blur', 'focus'])
const inputRef = ref(null)

const handleInput = (event) => {
  const raw = event.target.value
  emit('update:modelValue', props.type === 'number' && raw !== '' ? Number(raw) : raw)
}

defineExpose({
  focus: () => inputRef.value?.focus(),
})
</script>

<style scoped>
.input-wrapper {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.input-label {
  font-size: 14px;
  font-weight: 500;
  color: #1d1d1f;
}

.input {
  padding: 10px 14px;
  border: 1px solid #d1d1d6;
  border-radius: 8px;
  font-size: 14px;
  font-family: inherit;
  background: #fff;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.input:focus {
  outline: none;
  border-color: #0071e3;
  box-shadow: 0 0 0 3px rgba(0, 113, 227, 0.1);
}

.input-error {
  border-color: #ff3b30;
}

.input-error:focus {
  box-shadow: 0 0 0 3px rgba(255, 59, 48, 0.1);
}

.input-error-text {
  font-size: 12px;
  color: #ff3b30;
}

/* Sizes */
.input-sm { padding: 6px 10px; font-size: 12px; }
.input-md { padding: 10px 14px; font-size: 14px; }
.input-lg { padding: 14px 18px; font-size: 16px; }
</style>
