// messy cart module
// violates SRP, OCP, DIP — global state, no docs, poor names, magic numbers

var items = []
var discount_codes = { 'SAVE10': 10, 'SAVE20': 20, 'VIP': 30 }
var tax = 0.08

function add(n, p, q) {
    for (var i = 0; i < items.length; i++) {
        if (items[i].name == n) {
            items[i].qty = items[i].qty + q
            return
        }
    }
    items.push({ name: n, price: p, qty: q })
}

function remove(n) {
    for (var i = 0; i < items.length; i++) {
        if (items[i].name == n) {
            items.splice(i, 1)
            return
        }
    }
    console.log('item not found: ' + n)
}

function calc(code) {
    var sub = 0
    for (var i = 0; i < items.length; i++) {
        sub = sub + items[i].price * items[i].qty
    }
    var d = 0
    if (code && discount_codes[code]) {
        d = sub * discount_codes[code] / 100
    }
    var after_disc = sub - d
    var tax_amt = after_disc * tax
    var total = after_disc + tax_amt
    if (total > 200) {
        total = total - 10
    }
    return { subtotal: sub, discount: d, tax: tax_amt, total: total }
}

function receipt(code) {
    var t = calc(code)
    var r = '=== RECEIPT ===\n'
    for (var i = 0; i < items.length; i++) {
        r = r + items[i].name + ' x' + items[i].qty + ' @ $' + items[i].price.toFixed(2) + '\n'
    }
    r = r + '---------------\n'
    r = r + 'Subtotal : $' + t.subtotal.toFixed(2) + '\n'
    r = r + 'Discount : -$' + t.discount.toFixed(2) + '\n'
    r = r + 'Tax (8%) : $' + t.tax.toFixed(2) + '\n'
    r = r + 'TOTAL    : $' + t.total.toFixed(2) + '\n'
    return r
}

function save(key) {
    localStorage.setItem(key, JSON.stringify(items))
    console.log('cart saved')
}

function load(key) {
    var d = localStorage.getItem(key)
    if (d) {
        items = JSON.parse(d)
    } else {
        console.log('nothing saved under ' + key)
    }
}

function validate(item) {
    if (!item.name || item.name.trim() == '') {
        return false
    }
    if (typeof item.price != 'number' || item.price < 0) {
        return false
    }
    if (typeof item.qty != 'number' || item.qty < 1) {
        return false
    }
    return true
}

function clear_cart() {
    items = []
}
