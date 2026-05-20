<template>
  <div class="restocking">
    <div class="page-header">
      <h2>Restocking Planner</h2>
      <p>Set your budget and get AI-ranked recommendations from the demand forecast.</p>
    </div>

    <div v-if="loading" class="loading">Loading demand data...</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <!-- Budget slider card -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Available Budget</h3>
          <span class="budget-display">${{ budget.toLocaleString() }}</span>
        </div>
        <div class="slider-row">
          <span class="slider-bound">$0</span>
          <input
            type="range"
            min="0"
            max="50000"
            step="500"
            v-model.number="budget"
            class="budget-slider"
          />
          <span class="slider-bound">$50,000</span>
        </div>
        <div class="budget-meta">
          <span class="budget-used">
            Estimated cost: <strong>${{ recommendedCost.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</strong>
          </span>
          <span :class="['budget-remaining', budgetRemaining < 0 ? 'over' : '']">
            Remaining: <strong>${{ budgetRemaining.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</strong>
          </span>
        </div>
      </div>

      <!-- Recommendations card -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">Recommended Items ({{ recommendations.length }})</h3>
          <span class="card-meta">Sorted by forecasted demand — highest first</span>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          Increase your budget to see restocking recommendations.
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>Item</th>
                <th>SKU</th>
                <th>Trend</th>
                <th>Forecasted Demand</th>
                <th>Restock Qty</th>
                <th>Unit Cost</th>
                <th>Line Total</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendations" :key="item.id">
                <td><strong>{{ item.item_name }}</strong></td>
                <td><code class="sku">{{ item.item_sku }}</code></td>
                <td>
                  <span :class="['badge', item.trend]">{{ item.trend }}</span>
                </td>
                <td>{{ item.forecasted_demand.toLocaleString() }} units</td>
                <td>{{ item.forecasted_demand.toLocaleString() }}</td>
                <td>${{ item.unit_cost.toFixed(2) }}</td>
                <td><strong>${{ (item.forecasted_demand * item.unit_cost).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="card-footer">
          <button
            class="btn-place-order"
            :disabled="recommendations.length === 0 || submitting || submitted"
            @click="placeOrder"
          >
            <span v-if="submitting">Placing Order...</span>
            <span v-else-if="submitted">Order Placed!</span>
            <span v-else>Place Order</span>
          </button>
          <span v-if="submitted" class="success-msg">
            Order {{ lastOrderNumber }} submitted — view it in the Orders tab.
          </span>
        </div>
      </div>

      <!-- All demand items (for reference) -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">All Demand Forecast Items</h3>
          <span class="card-meta">Items not selected due to budget shown below</span>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>Item</th>
                <th>SKU</th>
                <th>Trend</th>
                <th>Current Demand</th>
                <th>Forecasted Demand</th>
                <th>Unit Cost</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in sortedDemand" :key="item.id" :class="{ 'row-selected': isRecommended(item.id) }">
                <td><strong>{{ item.item_name }}</strong></td>
                <td><code class="sku">{{ item.item_sku }}</code></td>
                <td>
                  <span :class="['badge', item.trend]">{{ item.trend }}</span>
                </td>
                <td>{{ item.current_demand.toLocaleString() }}</td>
                <td>{{ item.forecasted_demand.toLocaleString() }}</td>
                <td>${{ item.unit_cost.toFixed(2) }}</td>
                <td>
                  <span v-if="isRecommended(item.id)" class="badge success">In order</span>
                  <span v-else class="badge" style="background:#f1f5f9;color:#64748b;">Budget exceeded</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'

export default {
  name: 'Restocking',
  setup() {
    const loading = ref(true)
    const error = ref(null)
    const demandItems = ref([])
    const budget = ref(10000)
    const submitting = ref(false)
    const submitted = ref(false)
    const lastOrderNumber = ref('')

    const loadDemand = async () => {
      try {
        loading.value = true
        demandItems.value = await api.getRestockDemand()
      } catch (err) {
        error.value = 'Failed to load demand data: ' + err.message
      } finally {
        loading.value = false
      }
    }

    // Sort all items by forecasted_demand descending
    const sortedDemand = computed(() =>
      [...demandItems.value].sort((a, b) => b.forecasted_demand - a.forecasted_demand)
    )

    // Greedy selection: highest demand first until budget exhausted
    const recommendations = computed(() => {
      let remaining = budget.value
      const selected = []
      for (const item of sortedDemand.value) {
        const lineCost = item.forecasted_demand * item.unit_cost
        if (lineCost <= remaining) {
          selected.push(item)
          remaining -= lineCost
        }
      }
      return selected
    })

    const recommendedCost = computed(() =>
      recommendations.value.reduce((sum, item) => sum + item.forecasted_demand * item.unit_cost, 0)
    )

    const budgetRemaining = computed(() => budget.value - recommendedCost.value)

    const isRecommended = (id) => recommendations.value.some(r => r.id === id)

    const placeOrder = async () => {
      if (recommendations.value.length === 0) return
      submitting.value = true
      try {
        const items = recommendations.value.map(item => ({
          forecast_id: item.id,
          item_sku: item.item_sku,
          item_name: item.item_name,
          quantity: item.forecasted_demand,
          unit_cost: item.unit_cost,
        }))
        const order = await api.submitRestockOrder(items)
        lastOrderNumber.value = order.order_number
        submitted.value = true
      } catch (err) {
        error.value = 'Failed to place order: ' + err.message
      } finally {
        submitting.value = false
      }
    }

    // Reset submitted state when budget changes (new order possible)
    const resetSubmitted = () => { submitted.value = false }

    onMounted(loadDemand)

    return {
      loading,
      error,
      budget,
      sortedDemand,
      recommendations,
      recommendedCost,
      budgetRemaining,
      isRecommended,
      submitting,
      submitted,
      lastOrderNumber,
      placeOrder,
      resetSubmitted,
    }
  },
  watch: {
    budget() {
      this.submitted = false
    }
  }
}
</script>

<style scoped>
.restocking {
  padding-bottom: 2rem;
}

/* Budget slider */
.budget-display {
  font-size: 1.5rem;
  font-weight: 700;
  color: #2563eb;
  letter-spacing: -0.025em;
}

.slider-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin: 0.75rem 0 0.5rem;
}

.budget-slider {
  flex: 1;
  -webkit-appearance: none;
  appearance: none;
  height: 6px;
  border-radius: 999px;
  background: linear-gradient(to right, #2563eb 0%, #2563eb var(--pct, 20%), #e2e8f0 var(--pct, 20%), #e2e8f0 100%);
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #2563eb;
  border: 3px solid #fff;
  box-shadow: 0 1px 4px rgba(0,0,0,0.18);
  cursor: pointer;
}

.budget-slider::-moz-range-thumb {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #2563eb;
  border: 3px solid #fff;
  box-shadow: 0 1px 4px rgba(0,0,0,0.18);
  cursor: pointer;
}

.slider-bound {
  font-size: 0.8rem;
  color: #94a3b8;
  white-space: nowrap;
}

.budget-meta {
  display: flex;
  gap: 2rem;
  font-size: 0.875rem;
  color: #64748b;
  margin-top: 0.25rem;
}

.budget-remaining.over strong {
  color: #dc2626;
}

/* Table row highlight */
.row-selected td {
  background: #f0f9ff;
}

/* SKU code */
code.sku {
  background: #f1f5f9;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.8rem;
  color: #475569;
  font-family: "SF Mono", "Fira Code", monospace;
}

/* Empty state */
.empty-state {
  text-align: center;
  padding: 2.5rem;
  color: #94a3b8;
  font-size: 0.938rem;
}

/* Card footer with action */
.card-footer {
  display: flex;
  align-items: center;
  gap: 1.25rem;
  padding-top: 1rem;
  margin-top: 0.75rem;
  border-top: 1px solid #f1f5f9;
}

.btn-place-order {
  padding: 0.625rem 1.75rem;
  background: #2563eb;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s ease;
}

.btn-place-order:hover:not(:disabled) {
  background: #1d4ed8;
}

.btn-place-order:disabled {
  background: #93c5fd;
  cursor: not-allowed;
}

.success-msg {
  font-size: 0.875rem;
  color: #059669;
  font-weight: 500;
}

.card-meta {
  font-size: 0.813rem;
  color: #94a3b8;
}
</style>
