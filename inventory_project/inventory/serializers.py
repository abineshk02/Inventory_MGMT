from rest_framework import serializers
from .models import Product, StockTransaction

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'name', 'description', 'price', 'stock_quantity', 'created_at', 'updated_at']
        read_only_fields = ['stock_quantity','created_at','updated_at']

class ProductDetailSerializer(ProductSerializer):
    # If you want transactions included:
    transactions = serializers.SerializerMethodField()

    class Meta(ProductSerializer.Meta):
        fields = ProductSerializer.Meta.fields + ['transactions']

    def get_transactions(self, obj):
        qs = obj.transactions.order_by('-date')[:10]
        return StockTransactionSerializer(qs, many=True).data

class StockTransactionSerializer(serializers.ModelSerializer):
    created_by = serializers.StringRelatedField(read_only=True)
    class Meta:
        model = StockTransaction
        fields = ['id', 'product', 'quantity', 'transaction_type', 'created_by', 'date', 'note']
        read_only_fields = ['created_by', 'date']

    def validate(self, attrs):
        product = attrs.get('product')
        qty = attrs.get('quantity')
        ttype = attrs.get('transaction_type')
        if ttype == StockTransaction.TRANSACTION_OUT and product.stock_quantity < qty:
            raise serializers.ValidationError("Not enough stock for this product.")
        return attrs

    def create(self, validated_data):
        request = self.context.get('request', None)
        user = getattr(request, 'user', None)
        transaction = StockTransaction.objects.create(created_by=user, **validated_data)

        # Update product stock
        product = transaction.product
        if transaction.transaction_type == StockTransaction.TRANSACTION_IN:
            product.stock_quantity = product.stock_quantity + transaction.quantity
        else:  # OUT
            product.stock_quantity = product.stock_quantity - transaction.quantity
            if product.stock_quantity < 0:
                # Just in case, but validation should prevent
                product.stock_quantity = 0
        product.save()
        return transaction
