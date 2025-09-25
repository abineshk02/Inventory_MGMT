from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProductViewSet, StockTransactionViewSet, CurrentStockAPIView, LowStockAPIView, TotalSalesAPIView

router = DefaultRouter()
router.register(r'products', ProductViewSet)
router.register(r'transactions', StockTransactionViewSet, basename='transactions')

urlpatterns = [
    path('', include(router.urls)),
    path('reports/current-stock/', CurrentStockAPIView.as_view(), name='current-stock'),
    path('reports/low-stock/', LowStockAPIView.as_view(), name='low-stock'),
    path('reports/total-sales/', TotalSalesAPIView.as_view(), name='total-sales'),
]
