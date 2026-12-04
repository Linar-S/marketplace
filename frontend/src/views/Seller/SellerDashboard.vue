<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import {
  getShop,
  saveShop,
  getSellerProducts,
  createSellerProduct,
  updateSellerProduct,
  getPromoCodes,
  createPromoCode,
} from '@/api/seller'
import { extractErrorMessage } from '@/utils/errors'
import Button from '@/components/ui/Button.vue'
import Input from '@/components/ui/Input.vue'
import Card from '@/components/ui/Card.vue'

const router = useRouter()
const authStore = useAuthStore()

// State
const activeTab = ref('shop')
const loading = ref(false)
const error = ref(null)
const success = ref(null)

// Shop form
const shopName = ref('')
const shopSlug = ref('')
const shopLoading = ref(false)

// Products
const products = ref([])
const productsLoading = ref(false)
const showProductForm = ref(false)
const editingProduct = ref(null)
const productForm = ref({
  name: '',
  description: '',
  price: '',
  stock: 0,
  category_id: null,
  images: [],
  imagesRaw: '',
})
const productFormLoading = ref(false)
const productFormError = ref(null)

// Promo codes
const promoCodes = ref({})
const promoCodeForms = ref({})
const promoLoading = ref(false)

const tabs = [
  { id: 'shop', label: 'Магазин', icon: '🏪' },
  { id: 'products', label: 'Товары', icon: '📦' },
  { id: 'promos', label: 'Промокоды', icon: '🎫' },
]

// Fetch data
const fetchShop = async () => {
  try {
    const data = await getShop()
    if (data) {
      shopName.value = data.name
      shopSlug.value = data.slug
    }
  } catch (err) {
    error.value = extractErrorMessage(err, 'Не удалось загрузить магазин')
  }
}

const fetchProducts = async () => {
  productsLoading.value = true
  try {
    const data = await getSellerProducts()
    products.value = data || []
    // Initialize promo forms for each product
    for (const product of products.value) {
      if (!promoCodeForms.value[product.id]) {
        promoCodeForms.value[product.id] = { code: '', discount_percent: '' }
      }
    }
  } catch (err) {
    error.value = extractErrorMessage(err, 'Не удалось загрузить товары')
  } finally {
    productsLoading.value = false
  }
}

const fetchPromos = async () => {
  promoLoading.value = true
  try {
    const allPromos = {}
    for (const product of products.value) {
      const data = await getPromoCodes(product.id)
      allPromos[product.id] = data || []
    }
    promoCodes.value = allPromos
  } catch (err) {
    error.value = extractErrorMessage(err, 'Не удалось загрузить промокоды')
  } finally {
    promoLoading.value = false
  }
}

const loadAll = async () => {
  loading.value = true
  error.value = null
  try {
    await fetchShop()
    await fetchProducts()
    await fetchPromos()
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)

// Shop actions
const handleSaveShop = async () => {
  if (!shopName.value.trim()) {
    error.value = 'Введите название магазина'
    return
  }
  shopLoading.value = true
  error.value = null
  success.value = null
  try {
    await saveShop(shopName.value.trim())
    success.value = 'Название магазина сохранено'
    setTimeout(() => (success.value = null), 3000)
  } catch (err) {
    error.value = extractErrorMessage(err, 'Не удалось сохранить магазин')
  } finally {
    shopLoading.value = false
  }
}

// Product actions
const openProductForm = (product = null) => {
  editingProduct.value = product
  if (product) {
    productForm.value = {
      name: product.name,
      description: product.description || '',
      price: String(product.price),
      stock: product.stock,
      category_id: product.category_id,
      images: product.images || [],
      imagesRaw: (product.images || []).join('\n'),
    }
  } else {
    productForm.value = {
      name: '',
      description: '',
      price: '',
      stock: 0,
      category_id: null,
      images: [],
      imagesRaw: '',
    }
  }
  productFormError.value = null
  showProductForm.value = true
}

const closeProductForm = () => {
  showProductForm.value = false
  editingProduct.value = null
}

const handleSubmitProduct = async () => {
  productFormError.value = null
  productFormLoading.value = true

  const data = {
    name: productForm.value.name.trim(),
    description: productForm.value.description.trim() || null,
    price: Number(productForm.value.price),
    stock: Number(productForm.value.stock) || 0,
    category_id: productForm.value.category_id || null,
    images: productForm.value.images || [],
  }

  try {
    if (editingProduct.value) {
      await updateSellerProduct(editingProduct.value.id, data)
      success.value = 'Товар обновлён'
    } else {
      await createSellerProduct(data)
      success.value = 'Товар создан'
    }
    setTimeout(() => (success.value = null), 3000)
    closeProductForm()
    await fetchProducts()
  } catch (err) {
    productFormError.value = extractErrorMessage(err, 'Не удалось сохранить товар')
  } finally {
    productFormLoading.value = false
  }
}

// Promo actions
const handleCreatePromo = async (productId) => {
  const form = promoCodeForms.value[productId]
  if (!form?.code?.trim() || !form?.discount_percent) {
    error.value = 'Заполните все поля промокода'
    return
  }
  promoLoading.value = true
  error.value = null
  success.value = null
  try {
    await createPromoCode(productId, {
      code: form.code.trim().toUpperCase(),
      discount_percent: Number(form.discount_percent),
    })
    success.value = 'Промокод создан'
    setTimeout(() => (success.value = null), 3000)
    promoCodeForms.value[productId] = { code: '', discount_percent: '' }
    await fetchPromos()
  } catch (err) {
    error.value = extractErrorMessage(err, 'Не удалось создать промокод')
  } finally {
    promoLoading.value = false
  }
}

const goToPublicShop = () => {
  getShop().then((shop) => {
    if (shop?.slug) {
      router.push({ name: 'shop', params: { slug: shop.slug } })
    }
  })
}

const formatDate = (value) => {
  if (!value) return ''
  return new Date(value).toLocaleDateString('ru-RU')
}

const copyShopLink = () => {
  getShop().then((shop) => {
    if (shop?.slug) {
      const url = `${window.location.origin}/shop/${shop.slug}`
      navigator.clipboard.writeText(url)
      success.value = 'Ссылка скопирована!'
      setTimeout(() => (success.value = null), 3000)
    }
  })
}
</script>

<template>
  <div class="seller-dashboard">
    <div class="dashboard-header">
      <h1>Панель продавца</h1>
      <p class="subtitle">Управляйте своим магазином, товарами и промокодами</p>
    </div>

    <p v-if="error" class="error">{{ error }}</p>
    <p v-if="success" class="success">{{ success }}</p>

    <div class="tabs">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        :class="['tab', { active: activeTab === tab.id }]"
        @click="activeTab = tab.id"
      >
        <span class="tab-icon">{{ tab.icon }}</span>
        <span class="tab-label">{{ tab.label }}</span>
      </button>
    </div>

    <!-- Shop Tab -->
    <div v-if="activeTab === 'shop'" class="tab-content">
      <Card title="Настройки магазина">
        <template #actions>
          <Button variant="outline" @click="goToPublicShop" :disabled="loading">
            Открыть публичную страницу →
          </Button>
        </template>

        <div class="form-group">
          <label>Название магазина</label>
          <Input
            v-model="shopName"
            placeholder="Название вашего магазина"
            :disabled="shopLoading"
          />
        </div>
        <Button variant="primary" :loading="shopLoading" @click="handleSaveShop" fullWidth>
          Сохранить
        </Button>
      </Card>

      <Card title="Ваша ссылка для покупателей" v-if="!loading">
        <p class="muted">
          Отправьте эту ссылку покупателям, чтобы они видели только ваши товары:
        </p>
        <div class="shop-link">
          <code>{{ window.location.origin }}/shop/{{ shopSlug }}</code>
          <Button variant="text" size="sm" @click="copyShopLink">Копировать</Button>
        </div>
      </Card>
    </div>

    <!-- Products Tab -->
    <div v-if="activeTab === 'products'" class="tab-content">
      <div class="tab-header">
        <h2>Мои товары</h2>
        <Button variant="primary" @click="openProductForm">+ Добавить товар</Button>
      </div>

      <div v-if="productsLoading" class="loading">Загрузка товаров...</div>

      <p v-else-if="!products.length" class="empty">
        У вас пока нет товаров. Нажмите «Добавить товар», чтобы создать первый.
      </p>

      <div v-else class="products-grid">
        <Card
          v-for="product in products"
          :key="product.id"
          :title="product.name"
          :subtitle="`ID: ${product.id} · Остаток: ${product.stock} шт.`"
        >
          <template #actions>
            <Button variant="text" size="sm" @click="openProductForm(product)">Редактировать</Button>
          </template>
          <div class="product-info">
            <p v-if="product.description" class="description">{{ product.description }}</p>
            <div class="product-meta">
              <span class="price">{{ product.price }} ₽</span>
              <span class="stock" :class="{ 'in-stock': product.stock > 0 }">
                {{ product.stock > 0 ? 'В наличии' : 'Нет в наличии' }}
              </span>
            </div>
            <div v-if="product.images?.length" class="images">
          <img
                v-for="(img, i) in product.images"
                :key="i"
                :src="img"
                :alt="`${product.name} ${i + 1}`"
              />
            </div>
          </div>
        </Card>
      </div>
    </div>

    <!-- Promos Tab -->
    <div v-if="activeTab === 'promos'" class="tab-content">
      <h2>Промокоды</h2>

      <div v-if="promoLoading" class="loading">Загрузка промокодов...</div>

      <p v-else-if="!products.length" class="empty">
        Сначала создайте товары, чтобы добавлять к ним промокоды.
      </p>

      <div v-else class="promos-list">
        <div v-for="product in products" :key="product.id" class="promo-section">
          <h3>{{ product.name }}</h3>

          <div class="promo-form">
            <Input
              v-model="promoCodeForms[product.id].code"
              placeholder="Код промокода (например: SALE20)"
              class="promo-input"
              @keyup.enter="handleCreatePromo(product.id)"
            />
            <Input
              v-model="promoCodeForms[product.id].discount_percent"
              type="number"
              placeholder="Скидка %"
              min="1"
              max="90"
              class="promo-input"
              @keyup.enter="handleCreatePromo(product.id)"
            />
            <Button
              variant="primary"
              size="sm"
              :loading="promoLoading"
              @click="handleCreatePromo(product.id)"
            >
              Создать
            </Button>
          </div>

          <div v-if="promoCodes[product.id]?.length" class="existing-promos">
            <h4>Существующие промокоды:</h4>
            <table class="promo-table">
              <thead>
                <tr>
                  <th>Код</th>
                  <th>Скидка</th>
                  <th>Создан</th>
                  <th>Статус</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="promo in promoCodes[product.id]" :key="promo.id">
                  <td><code>{{ promo.code }}</code></td>
                  <td>{{ promo.discount_percent }}%</td>
                  <td>{{ formatDate(promo.created_at) }}</td>
                  <td>
                    <span
                      :class="[
                        'status-badge',
                        promo.used_at ? 'used' : 'active',
                      ]"
                    >
                      {{ promo.used_at ? 'Использован' : 'Активен' }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <p v-else class="muted">Промокодов пока нет.</p>
        </div>
      </div>
    </div>

    <!-- Product Form Modal -->
    <div v-if="showProductForm" class="modal-overlay" @click.self="closeProductForm">
      <div class="modal" @click.stop>
        <div class="modal-header">
          <h2>{{ editingProduct ? 'Редактировать товар' : 'Новый товар' }}</h2>
          <Button variant="text" @click="closeProductForm">×</Button>
        </div>

        <p v-if="productFormError" class="error">{{ productFormError }}</p>

        <div class="form-group">
          <label>Название *</label>
          <Input v-model="productForm.name" placeholder="Название товара" required />
        </div>

        <div class="form-group">
          <label>Описание</label>
          <textarea
            v-model="productForm.description"
            placeholder="Описание товара"
            rows="4"
          ></textarea>
        </div>

        <div class="form-row">
          <div class="form-group">
            <label>Цена *</label>
            <Input
              v-model="productForm.price"
              type="number"
              step="0.01"
              min="0.01"
              placeholder="0.00"
              required
            />
          </div>
          <div class="form-group">
            <label>Остаток *</label>
            <Input
              v-model="productForm.stock"
              type="number"
              min="0"
              placeholder="0"
              required
            />
          </div>
        </div>

        <div class="form-group">
          <label>Категория (ID)</label>
          <Input
            v-model="productForm.category_id"
            type="number"
            placeholder="Оставьте пустым"
          />
        </div>

        <div class="form-group">
          <label>Фото (URL, до 5 шт., каждое с новой строки)</label>
          <textarea
            v-model="productForm.imagesRaw"
            placeholder="https://example.com/image1.jpg&#10;https://example.com/image2.jpg"
            rows="3"
          ></textarea>
        </div>

        <div class="modal-actions">
          <Button variant="outline" @click="closeProductForm">Отмена</Button>
          <Button variant="primary" :loading="productFormLoading" @click="handleSubmitProduct">
            {{ editingProduct ? 'Сохранить' : 'Создать' }}
          </Button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.seller-dashboard {
  padding: 24px;
  max-width: 1000px;
  margin: 0 auto;
}

.dashboard-header {
  margin-bottom: 24px;
}

.dashboard-header h1 {
  margin: 0 0 8px;
  font-size: 28px;
  font-weight: 700;
  color: #1d1d1f;
}

.subtitle {
  margin: 0;
  color: #6e6e73;
}

.error {
  background: #fff5f5;
  border: 1px solid #ffc0c0;
  color: #c00;
  padding: 12px 16px;
  border-radius: 8px;
  margin-bottom: 16px;
}

.success {
  background: #f0fff4;
  border: 1px solid #9ae6b4;
  color: #276749;
  padding: 12px 16px;
  border-radius: 8px;
  margin-bottom: 16px;
}

.tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 24px;
  border-bottom: 1px solid #e5e5e7;
  padding-bottom: 8px;
}

.tab {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border: none;
  background: transparent;
  color: #6e6e73;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  border-radius: 8px;
  transition: all 0.15s;
}

.tab:hover {
  background: #f5f5f7;
  color: #1d1d1f;
}

.tab.active {
  background: #0071e3;
  color: #fff;
}

.tab-icon {
  font-size: 16px;
}

.tab-content {
  animation: fadeIn 0.2s;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.form-group {
  margin-bottom: 16px;
}

.form-group label {
  display: block;
  margin-bottom: 6px;
  font-size: 14px;
  font-weight: 600;
  color: #1d1d1f;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.products-grid {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.product-info {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.description {
  margin: 0;
  color: #6e6e73;
  font-size: 14px;
  line-height: 1.5;
}

.product-meta {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.price {
  font-size: 18px;
  font-weight: 700;
  color: #0071e3;
}

.stock {
  font-size: 13px;
  font-weight: 500;
  padding: 2px 8px;
  border-radius: 4px;
}

.stock.in-stock {
  background: #d4edda;
  color: #155724;
}

.stock:not(.in-stock) {
  background: #f8d7da;
  color: #721c24;
}

.images {
  display: flex;
  gap: 8px;
  margin-top: 8px;
}

.images img {
  width: 60px;
  height: 60px;
  object-fit: cover;
  border-radius: 6px;
  border: 1px solid #e5e5e7;
}

.tab-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.tab-header h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}

.empty {
  text-align: center;
  padding: 40px 20px;
  color: #6e6e73;
}

.loading {
  text-align: center;
  padding: 40px;
  color: #6e6e73;
}

/* Promos */
.promos-list {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.promo-section {
  background: #fff;
  border: 1px solid #e5e5e7;
  border-radius: 12px;
  padding: 20px;
}

.promo-section h3 {
  margin: 0 0 16px;
  font-size: 16px;
  font-weight: 600;
  color: #1d1d1f;
}

.promo-form {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.promo-input {
  flex: 1;
  min-width: 140px;
}

.promo-input input {
  width: 100%;
}

.existing-promos h4 {
  margin: 0 0 12px;
  font-size: 14px;
  font-weight: 600;
  color: #6e6e73;
}

.promo-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.promo-table th,
.promo-table td {
  padding: 10px 12px;
  text-align: left;
  border-bottom: 1px solid #e5e5e7;
}

.promo-table th {
  font-weight: 600;
  color: #6e6e73;
  font-size: 12px;
  text-transform: uppercase;
}

.promo-table code {
  background: #f5f5f7;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}

.status-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 500;
}

.status-badge.active {
  background: #d4edda;
  color: #155724;
}

.status-badge.used {
  background: #f8d7da;
  color: #721c24;
}

.muted {
  color: #6e6e73;
  font-size: 14px;
}

.shop-link {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.shop-link code {
  background: #f5f5f7;
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 14px;
  flex: 1;
  min-width: 200px;
}

/* Modal */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  z-index: 1000;
  animation: fadeIn 0.2s;
}

.modal {
  background: #fff;
  border-radius: 16px;
  padding: 24px;
  width: 100%;
  max-width: 560px;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}

.modal-header h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
}

textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #d1d1d6;
  border-radius: 8px;
  font-family: inherit;
  font-size: 14px;
  resize: vertical;
  box-sizing: border-box;
}

textarea:focus {
  outline: none;
  border-color: #0071e3;
  box-shadow: 0 0 0 3px rgba(0, 113, 227, 0.15);
}

@media (max-width: 768px) {
  .form-row {
    grid-template-columns: 1fr;
  }

  .promo-form {
    flex-direction: column;
  }

  .promo-input {
    width: 100%;
  }
}
</style>