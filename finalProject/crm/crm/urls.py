"""
URL configuration for crm project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from tkinter.font import names

from django.contrib import admin
from django.urls import path
from newcrm import views
urlpatterns = [
    path('admin/', admin.site.urls),
    path('',views.login,name='login'),
    path('selectUser',views.selectUser,name='selectUser'),
    path('regCoordinator',views.regCoordinator,name='regCoordinator'),
    path('regCustomer',views.regCustomer, name='regCustomer'),
    path('logout',views.logout, name='logout'),
    path('profile', views.profile, name='profile'),
    path('profile1', views.profile1, name='profile1'),
    path('profile2', views.profile2, name='profile2'),
    path('activate/<str:email>/', views.activate_coordinator, name='activate_coordinator'),
    path('serviceReg',views.serviceReg),
    path('serviceReport',views.serviceReport,name="serviceReport"),
    path("serviceReport/pdf/<int:pk>/", views.service_pdf, name="service_pdf"),
    path("serviceReport/edit/<int:pk>/", views.edit_service, name="edit_service"),
    path("edit_service/<int:pk>/", views.edit_service, name="edit_service"),
    path('addRemainder',views.addRemainder),
    path('createMessage',views.createMessage),
    path('email-history', views.emailHistory, name='emailHistory'),
    path('downloadAttachment/<int:pk>/', views.download_attachment, name='downloadAttachment'),
    path('pendingPayment',views.pendingPayment),
    path('completedPayment',views.completedPayment),
    path('paymentHistory',views.paymentHistory),
    path('Receipt',views.Receipt),
    path('serviceHistory',views.serviceHistory,name="serviceHistory"),
    path('cusWiseReport',views.cusWiseReport,name="cusWiseReport"),
    path('deliveryReport',views.deliveryReport,name="deliveryReport"),
    path("upload-courier-slip/<int:pk>/", views.upload_courier_slip, name="upload_courier_slip"),
    path("delivery-pdf/<int:pk>/", views.delivery_pdf, name="delivery_pdf"),
    path('billReport',views.billReport,name="billReport"),
    path("addCategory", views.addCategory, name="addCategory"),
    path("productCategory", views.productCategoryView, name="productCategory"),
    path('productList', views.productList, name="productList"),
    path('addProduct', views.addProduct, name="addProduct"),
    path("Spares", views.Spares, name="Spares"),
    path("addSpare", views.add_spare, name="addSpare"),
    path("updateStock/<int:spare_id>", views.update_stock, name="updateStock"),
    path("cusproductCategory", views.cusproductCategory, name="cusproductCategory"),
    path("cusproductList", views.cusproductList, name="cusproductList"),
    path("cusSpares", views.cusSpares, name="cusSpares"),
    path("searchSpares", views.search_spares, name="searchSpares"),
    path("cusserviceReg", views.cusserviceReg, name="cusserviceReg"),
    path('saleOrder/', views.SaleOrder, name='saleOrder'),
    path('getCustomer/', views.getCustomer, name='getCustomer'),
    path('saveOrder/', views.saveOrder, name='saveOrder'),
    path('cuspaymentHistory', views.customerOrders, name='cuspaymentHistory'),
    path('pay', views.pay, name='pay'),
    path('payment_success', views.payment_success, name='payment_success'),
    path('cuspendingPayment', views.cuspendingPayment, name='cuspendingPayment'),
    path('cuscompletedPayment', views.cuscompletedPayment, name='cuscompletedPayment'),
    path('forgot',views.forgotPass,name='forgot'),
    path('reset/<token>',views.reset_password,name='reset_password'),
    path("update-status/<int:ticket_id>/", views.update_status, name="update_status"),
    path("cusserviceReport",views.cusserviceReport,name="cusserviceReport"),
    path("cusserviceHistory",views.cusserviceHistory,name="cusserviceHistory"),
    path("coReport",views.coReport,name="coReport"),
    path("cusReport",views.cusReport,name="cusReport"),
    path("serviceReport2",views.serviceReport2,name="serviceReport2"),
]

