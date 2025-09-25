from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.db.models import Sum, F
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from .models import Product, StockTransaction
from .serializers import ProductSerializer, ProductDetailSerializer, StockTransactionSerializer
from .permissions import IsAdminOrReadOnly

# Reports APIs
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all().order_by('name')
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ProductDetailSerializer
        return ProductSerializer

class StockTransactionViewSet(mixins.CreateModelMixin,
                              mixins.ListModelMixin,
                              mixins.RetrieveModelMixin,
                              viewsets.GenericViewSet):
    queryset = StockTransaction.objects.select_related('product','created_by').all().order_by('-date')
    serializer_class = StockTransactionSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    # Optional: a quick endpoint to list transactions per product
    @action(detail=False, methods=['get'], url_path='by-product/(?P<product_id>[^/.]+)')
    def by_product(self, request, product_id=None):
        qs = self.queryset.filter(product_id=product_id)
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)



class CurrentStockAPIView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        qs = Product.objects.all().values('id','name','stock_quantity','price')
        return Response(list(qs))

class LowStockAPIView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        # threshold via query param ?threshold=5, default 5
        try:
            threshold = int(request.query_params.get('threshold', 5))
        except:
            threshold = 5
        qs = Product.objects.filter(stock_quantity__lt=threshold).values('id','name','stock_quantity','price')
        return Response(list(qs))

class TotalSalesAPIView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        # total quantity sold and total revenue generated (assuming product.price * qty at time of query)
        sales = StockTransaction.objects.filter(transaction_type=StockTransaction.TRANSACTION_OUT)
        total_qty = sales.aggregate(total_qty=Sum('quantity'))['total_qty'] or 0

        # Revenue aggregation by joining product price * total qty per product
        revenue_qs = sales.values('product').annotate(qty=Sum('quantity'), price=F('product__price'))
        total_revenue = 0
        for row in revenue_qs:
            # price is from annotation; in some DBs F('product__price') will be name 'product__price'
            price = row.get('price') or Product.objects.filter(id=row['product']).values_list('price',flat=True).first() or 0
            total_revenue += float(price) * int(row['qty'])

        return Response({
            "total_quantity_sold": total_qty,
            "total_revenue_estimate": total_revenue
        })
