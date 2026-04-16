"""
Inventory management module.

This module provides classes and functions for managing inventory data,
including calculating prices, generating reports, and saving/loading data.
"""

import json
import math
import os

# Named constants for discount structures
DISCOUNT_STRUCTURES = {
    'A': 0.10,
    'B': 0.20,
    'C': 0.05,
}

# Named constant for bulk discount threshold
BULK_DISCOUNT_THRESHOLD = 500

# Named constant for bulk discount amount
BULK_DISCOUNT_AMOUNT = 25

class InventoryItem:
    """
    Represents an inventory item.

    Attributes:
        price (float): The price of the item.
        quantity (int): The quantity of the item.
        item_type (str): The type of the item.
    """

    def __init__(self, price, quantity, item_type):
        """
        Initializes an InventoryItem instance.

        Args:
            price (float): The price of the item.
            quantity (int): The quantity of the item.
            item_type (str): The type of the item.
        """
        self.price = price
        self.quantity = quantity
        self.item_type = item_type

    def calculate_total(self):
        """
        Calculates the total price of the item, including discounts.

        Returns:
            float: The total price of the item.
        """
        base_price = self.price * self.quantity
        discount = self.apply_discount(base_price)
        bulk_discount = self.apply_bulk_discount(base_price)
        return base_price - discount - bulk_discount

    def apply_discount(self, base_price):
        """
        Applies the discount for the item type.

        Args:
            base_price (float): The base price of the item.

        Returns:
            float: The discount amount.
        """
        discount_structure = DISCOUNT_STRUCTURES.get(self.item_type)
        if discount_structure:
            return base_price * discount_structure
        return 0

    def apply_bulk_discount(self, base_price):
        """
        Applies the bulk discount if the total price exceeds the threshold.

        Args:
            base_price (float): The base price of the item.

        Returns:
            float: The bulk discount amount.
        """
        if base_price > BULK_DISCOUNT_THRESHOLD:
            return BULK_DISCOUNT_AMOUNT
        return 0

class Inventory:
    """
    Represents an inventory.

    Attributes:
        items (list): A list of InventoryItem instances.
    """

    def __init__(self):
        """
        Initializes an Inventory instance.
        """
        self.items = []

    def add_item(self, item):
        """
        Adds an item to the inventory.

        Args:
            item (InventoryItem): The item to add.
        """
        self.items.append(item)

    def generate_report(self):
        """
        Generates a report for the inventory.

        Returns:
            str: The report.
        """
        report = ""
        total = 0
        for item in self.items:
            report += f"{item.item_type} x{item.quantity} @ ${item.price} = ${item.calculate_total()}\n"
            total += item.calculate_total()
        report += f"---\nTOTAL: ${total:.2f}"
        return report

    def save_to_file(self, filename):
        """
        Saves the inventory to a file.

        Args:
            filename (str): The filename to save to.
        """
        try:
            with open(filename, 'w') as file:
                json.dump([{
                    'price': item.price,
                    'quantity': item.quantity,
                    'item_type': item.item_type
                } for item in self.items], file)
            print(f"Saved to {filename}")
        except Exception as e:
            print(f"Error saving to {filename}: {e}")

    def load_from_file(self, filename):
        """
        Loads the inventory from a file.

        Args:
            filename (str): The filename to load from.
        """
        try:
            with open(filename, 'r') as file:
                data = json.load(file)
                self.items = [InventoryItem(item['price'], item['quantity'], item['item_type']) for item in data]
        except Exception as e:
            print(f"Error loading from {filename}: {e}")

class Manager:
    """
    Represents a manager.

    Attributes:
        data (dict): A dictionary of data.
    """

    def __init__(self):
        """
        Initializes a Manager instance.
        """
        self.data = {}

    def add_data(self, key, value):
        """
        Adds data to the manager.

        Args:
            key (str): The key to add.
            value (int): The value to add.
        """
        self.data[key] = value

    def get_data(self, key):
        """
        Gets data from the manager.

        Args:
            key (str): The key to get.

        Returns:
            int: The value associated with the key.
        """
        return self.data.get(key)

    def delete_data(self, key):
        """
        Deletes data from the manager.

        Args:
            key (str): The key to delete.
        """
        if key in self.data:
            del self.data[key]

    def process_data(self):
        """
        Processes the data in the manager.

        Returns:
            list: A list of processed data.
        """
        return [f"{key}:HIGH" if value > 100 else f"{key}:MED" if value > 50 else f"{key}:LOW" for key, value in self.data.items()]

    def save_file(self, filename):
        """
        Saves the data to a file.

        Args:
            filename (str): The filename to save to.
        """
        try:
            with open(filename, 'w') as file:
                json.dump(self.data, file)
        except Exception as e:
            print(f"Error saving to {filename}: {e}")

    def load_file(self, filename):
        """
        Loads the data from a file.

        Args:
            filename (str): The filename to load from.
        """
        try:
            with open(filename, 'r') as file:
                self.data = json.load(file)
        except Exception as e:
            print(f"Error loading from {filename}: {e}")

    def export_csv(self, filename):
        """
        Exports the data to a CSV file.

        Args:
            filename (str): The filename to export to.
        """
        try:
            with open(filename, 'w') as file:
                file.write("key,value\n")
                for key, value in self.data.items():
                    file.write(f"{key},{value}\n")
        except Exception as e:
            print(f"Error exporting to {filename}: {e}")

def main():
    # Create an inventory
    inventory = Inventory()

    # Add items to the inventory
    inventory.add_item(InventoryItem(10.0, 2, 'A'))
    inventory.add_item(InventoryItem(20.0, 3, 'B'))
    inventory.add_item(InventoryItem(5.0, 4, 'C'))

    # Generate a report
    report = inventory.generate_report()
    print(report)

    # Save the inventory to a file
    inventory.save_to_file('inventory.json')

    # Load the inventory from a file
    inventory.load_from_file('inventory.json')

    # Create a manager
    manager = Manager()

    # Add data to the manager
    manager.add_data('key1', 100)
    manager.add_data('key2', 50)
    manager.add_data('key3', 200)

    # Process the data
    processed_data = manager.process_data()
    print(processed_data)

    # Save the data to a file
    manager.save_file('data.json')

    # Load the data from a file
    manager.load_file('data.json')

    # Export the data to a CSV file
    manager.export_csv('data.csv')

if __name__ == '__main__':
    main()