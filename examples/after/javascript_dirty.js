/**
 * Cart module.
 * @module Cart
 */

/**
 * Represents a cart item.
 * @typedef {Object} CartItem
 * @property {string} name - Item name.
 * @property {number} price - Item price.
 * @property {number} qty - Item quantity.
 */

/**
 * Represents a discount code.
 * @typedef {Object} DiscountCode
 * @property {string} code - Discount code.
 * @property {number} percentage - Discount percentage.
 */

/**
 * Cart class.
 * @class Cart
 */
class Cart {
  /**
   * Creates a new cart instance.
   */
  constructor() {
    /**
     * Cart items.
     * @type {CartItem[]}
     */
    this.items = [];

    /**
     * Discount codes.
     * @type {DiscountCode[]}
     */
    this.discountCodes = [
      { code: 'SAVE10', percentage: 10 },
      { code: 'SAVE20', percentage: 20 },
      { code: 'VIP', percentage: 30 },
    ];

    /**
     * Tax rate.
     * @type {number}
     */
    this.taxRate = 0.08;
  }

  /**
   * Adds an item to the cart.
   * @param {CartItem} item - Item to add.
   */
  addItem(item) {
    if (!this.validateItem(item)) {
      throw new Error('Invalid item');
    }

    const existingItem = this.items.find((i) => i.name === item.name);
    if (existingItem) {
      existingItem.qty += item.qty;
    } else {
      this.items.push(item);
    }
  }

  /**
   * Removes an item from the cart.
   * @param {string} name - Item name to remove.
   */
  removeItem(name) {
    const index = this.items.findIndex((item) => item.name === name);
    if (index !== -1) {
      this.items.splice(index, 1);
    } else {
      throw new Error(`Item not found: ${name}`);
    }
  }

  /**
   * Calculates the total cost of the cart.
   * @param {string} [discountCode] - Discount code to apply.
   * @returns {Object} Total cost.
   */
  calculateTotal(discountCode) {
    const subtotal = this.items.reduce((acc, item) => acc + item.price * item.qty, 0);
    const discount = this.getDiscount(discountCode, subtotal);
    const tax = this.getTax(subtotal - discount);
    const total = subtotal - discount + tax;

    return {
      subtotal,
      discount,
      tax,
      total,
    };
  }

  /**
   * Gets the discount amount for a given discount code.
   * @param {string} [discountCode] - Discount code to apply.
   * @param {number} subtotal - Subtotal cost.
   * @returns {number} Discount amount.
   */
  getDiscount(discountCode, subtotal) {
    const discountCodeObj = this.discountCodes.find((code) => code.code === discountCode);
    if (discountCodeObj) {
      return subtotal * (discountCodeObj.percentage / 100);
    }
    return 0;
  }

  /**
   * Gets the tax amount for a given subtotal.
   * @param {number} subtotal - Subtotal cost.
   * @returns {number} Tax amount.
   */
  getTax(subtotal) {
    return subtotal * this.taxRate;
  }

  /**
   * Generates a receipt for the cart.
   * @param {string} [discountCode] - Discount code to apply.
   * @returns {string} Receipt.
   */
  generateReceipt(discountCode) {
    const total = this.calculateTotal(discountCode);
    const receipt = `=== RECEIPT ===\n`;
    this.items.forEach((item) => {
      receipt += `${item.name} x${item.qty} @ $${item.price.toFixed(2)}\n`;
    });
    receipt += '---------------\n';
    receipt += `Subtotal : $${total.subtotal.toFixed(2)}\n`;
    receipt += `Discount : -$${total.discount.toFixed(2)}\n`;
    receipt += `Tax (8%) : $${total.tax.toFixed(2)}\n`;
    receipt += `TOTAL    : $${total.total.toFixed(2)}\n`;
    return receipt;
  }

  /**
   * Saves the cart to local storage.
   * @param {string} key - Key to save under.
   */
  saveToLocalStorage(key) {
    try {
      localStorage.setItem(key, JSON.stringify(this.items));
    } catch (error) {
      throw new Error(`Error saving to local storage: ${error.message}`);
    }
  }

  /**
   * Loads the cart from local storage.
   * @param {string} key - Key to load from.
   */
  loadFromLocalStorage(key) {
    try {
      const storedItems = localStorage.getItem(key);
      if (storedItems) {
        this.items = JSON.parse(storedItems);
      }
    } catch (error) {
      throw new Error(`Error loading from local storage: ${error.message}`);
    }
  }

  /**
   * Validates a cart item.
   * @param {CartItem} item - Item to validate.
   * @returns {boolean} Whether the item is valid.
   */
  validateItem(item) {
    if (!item.name || item.name.trim() === '') {
      return false;
    }
    if (typeof item.price !== 'number' || item.price < 0) {
      return false;
    }
    if (typeof item.qty !== 'number' || item.qty < 1) {
      return false;
    }
    return true;
  }

  /**
   * Clears the cart.
   */
  clearCart() {
    this.items = [];
  }
}

// Example usage:
const cart = new Cart();
cart.addItem({ name: 'Item 1', price: 10.99, qty: 2 });
cart.addItem({ name: 'Item 2', price: 5.99, qty: 1 });
console.log(cart.generateReceipt('SAVE10'));