from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, BasePermission
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Sum, Count
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
import logging
from django.http import FileResponse
from django.conf import settings
from pathlib import Path

from .models import (
    WeightBridgeEntry,
    DeductionConfig,
    WeightBridgeDeduction,
    ProteinDeduction,
    MoistureDeduction,
    BardanaDeduction,
    ExtraDeduction,
)
from django.db.models import Sum
from apps.purchase_orders.models import PurchaseOrder
from apps.core.storage import image_storage_service
from .serializers import (
    WeightBridgeEntrySerializer,
    DeductionConfigSerializer,
    WeightBridgeDeductionSerializer,
    DeductionCreateSerializer,
    DeductionSummarySerializer,
    ProteinDeductionSerializer,
    MoistureDeductionSerializer,
    BardanaDeductionSerializer,
    ExtraDeductionSerializer,
    OperatorDeductionSerializer,
    OperatorDeductionInputSerializer,
    OperatorCreateDeductionSerializer,
    AdminDeductionUpdateSerializer,
    AllDeductionsSerializer,
    POComparisonSerializer,
    POComparisonSummarySerializer,
    WeightBridgeEntryWithDeductionSerializer,
    AdminProteinDeductionSerializer,
    AdminMoistureDeductionSerializer,
    AdminExtraDeductionSerializer
)

logger = logging.getLogger(__name__)


class IsAdminUser(BasePermission):
    """Custom permission to only allow admin users."""
    
    def has_permission(self, request, view):
        """Check if user is admin."""
        return bool(request.user and request.user.is_authenticated and request.user.role == 'ADMIN')




class WeightBridgeEntryViewSet(viewsets.ModelViewSet):
    """ViewSet for weight bridge entries."""
    
    serializer_class = WeightBridgeEntrySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['vehicle_no', 'supplier', 'entry_time', 'truckout', 'po_no']
    search_fields = ['vehicle_no', 'supplier__name', 'po_no', 'bill_no']
    ordering_fields = ['entry_time', 'net_weight', 'bill_weight', 'total_amt']
    ordering = ['-entry_time']
    
    def get_queryset(self):
        """Override to filter entries where truckout=False by default."""
        queryset = WeightBridgeEntry.objects.all()
        
        # For the main list endpoint, only return entries where truckout=False
        if self.action == 'list':
            queryset = queryset.filter(truckout=False)
        # For truck_out action, we need all entries to find the one to mark as out
        elif self.action == 'truck_out':
            queryset = WeightBridgeEntry.objects.all()
        # For truckout_entries action, we need all entries to filter by truckout=True
        elif self.action == 'truckout_entries':
            queryset = WeightBridgeEntry.objects.all()
        # For today_summary action, we need all entries to get today's summary
        elif self.action == 'today_summary':
            queryset = WeightBridgeEntry.objects.all()
        # For other actions that need all entries
        elif self.action in ['without_deductions', 'today_vehicles', 'vehicle_details', 'all_with_deductions_and_po']:
            queryset = WeightBridgeEntry.objects.all()
        
        return queryset
    
    def create(self, request, *args, **kwargs):
        """Create a new weight bridge entry and update PO status."""
        # Check if PO is closed before creating entry
        po_no = request.data.get('po_no')
        if po_no:
            try:
                po = PurchaseOrder.objects.get(po_no=po_no)
                if po.status == 'CLOSED':
                    return Response(
                        {
                            "error": "PO already closed",
                            "message": f"Purchase Order {po_no} is already closed and cannot accept new entries."
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except PurchaseOrder.DoesNotExist:
                return Response(
                    {
                        "error": "PO not found",
                        "message": f"Purchase Order {po_no} does not exist."
                    },
                    status=status.HTTP_404_NOT_FOUND
                )
        
        # Call the parent create method
        response = super().create(request, *args, **kwargs)
        
        # Update PurchaseOrder status based on delivery_type
        try:
            # Get the created weight entry from the response
            weight_entry_data = response.data
            po_no = weight_entry_data.get('po_no')
            weight_entry_id = weight_entry_data.get('weight_entry_id')
            
            bill_weight = weight_entry_data.get('bill_weight', 0)
            bill_weight_decimal = Decimal(str(bill_weight)) if bill_weight else Decimal('0')
            if po_no and weight_entry_id and bill_weight_decimal > 0:
                # Get the created weight entry with its calculated delivery_type
                weight_entry = WeightBridgeEntry.objects.get(weight_entry_id=weight_entry_id)
                
                # Update PO status based on the entry's delivery_type
                po = PurchaseOrder.objects.filter(po_no=po_no).first()
                if po:
                    if weight_entry.delivery_type == 'PARTIAL':
                        if po.status != 'PARTIAL':
                            po.status = 'PARTIAL'
                            po.save(update_fields=['status'])
                            logger.info(f"Updated PO {po_no} status to PARTIAL based on delivery_type")
                    elif weight_entry.delivery_type == 'FULL':
                        if po.status != 'FULL':
                            po.status = 'FULL'
                            po.save(update_fields=['status'])
                            logger.info(f"Updated PO {po_no} status to FULL based on delivery_type")
                    
                    logger.info(f"Weight entry {weight_entry_id} has delivery_type: {weight_entry.delivery_type}")
        except Exception as e:
            logger.error(f"Error updating PO status for {po_no}: {str(e)}")
            # Swallow status computation errors to not block truck in
            pass
        
        return response
    
    @action(detail=True, methods=['post'])
    def generate_pdf(self, request, pk=None):
        """
        Generate PDF from session images after weight bridge entry creation
        """
        try:
            weight_entry = self.get_object()
            entry_id = str(weight_entry.weight_entry_id)
            
            logger.info(f"PDF generation requested for entry: {entry_id}")
            
            # Get session ID from request or weight entry
            session_id = request.data.get('session_id')
            if not session_id:
                logger.error(f"No session_id provided for entry: {entry_id}")
                return Response({
                    'success': False,
                    'error': 'Session ID is required to generate PDF'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            logger.info(f"Session ID: {session_id} for entry: {entry_id}")
            
            # Determine if UP vehicle based on vehicle number
            vehicle_no = weight_entry.vehicle_no
            is_up_vehicle = vehicle_no.upper().startswith('UP') if vehicle_no else True
            
            logger.info(f"Vehicle: {vehicle_no}, Is UP: {is_up_vehicle}")
            
            # Get bilti data from request if provided
            bilti_data = request.data.get('bilti_data')
            
            # Get session data from request if provided (for manual entries)
            session_data = request.data.get('session_data')
            
            # Generate PDF with both scanned and manual entries
            pdf_result = image_storage_service.create_pdf_from_images(
                str(weight_entry.weight_entry_id),
                session_id,
                is_up_vehicle,
                bilti_data,
                session_data
            )
            
            logger.info(f"PDF generation result: {pdf_result}")
            
            if pdf_result['success']:
                return Response({
                    'success': True,
                    'message': 'PDF generated successfully',
                    'data': {
                        'pdf_filename': pdf_result['pdf_filename'],
                        'documents_used': pdf_result['documents_used'],
                        'entry_id': str(weight_entry.weight_entry_id)
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'error': pdf_result['error'],
                    'missing_documents': pdf_result.get('missing_documents', [])
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"Error generating PDF: {str(e)}")
            return Response({
                'success': False,
                'error': f'Failed to generate PDF: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['get'])
    def download_pdf(self, request, pk=None):
        """
        Download PDF for a weight bridge entry (local or S3)
        """
        try:
            weight_entry = self.get_object()
            entry_id = str(weight_entry.weight_entry_id)
            
            # Get PDF path
            pdf_path = image_storage_service.get_pdf_path(entry_id)
            
            if not pdf_path:
                return Response({
                    'success': False,
                    'error': 'PDF not found for this entry'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Check if using S3
            if image_storage_service.use_s3 and pdf_path.startswith(image_storage_service.entry_pdfs_prefix):
                # Generate S3 presigned URL for download
                try:
                    url = image_storage_service.s3_client.generate_presigned_url(
                        'get_object',
                        Params={'Bucket': image_storage_service.bucket_name, 'Key': pdf_path},
                        ExpiresIn=3600  # URL expires in 1 hour
                    )
                    return Response({
                        'success': True,
                        'download_url': url,
                        'filename': f"{entry_id}.pdf"
                    }, status=status.HTTP_200_OK)
                except Exception as e:
                    logger.error(f"Error generating S3 presigned URL: {str(e)}")
                    return Response({
                        'success': False,
                        'error': 'Failed to generate download URL'
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            else:
                # Local file download
                pdf_file = open(pdf_path, 'rb')
                response = FileResponse(pdf_file, content_type='application/pdf')
                response['Content-Disposition'] = f'attachment; filename="{entry_id}.pdf"'
                return response
            
        except Exception as e:
            logger.error(f"Error downloading PDF: {str(e)}")
            return Response({
                'success': False,
                'error': f'Failed to download PDF: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['get'])
    def deduction(self, request, pk=None):
        """Get deduction details for a weight bridge entry."""
        try:
            weight_entry = self.get_object()
            deduction = WeightBridgeDeduction.objects.get(weight_entry=weight_entry)
            serializer = AllDeductionsSerializer(deduction)
            return Response(serializer.data)
        except WeightBridgeDeduction.DoesNotExist:
            return Response(
                {"detail": "No deduction found for this weight entry"},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['patch'])
    def admin_update_deduction(self, request, pk=None):
        """Admin endpoint to update deduction percentages using weight entry ID."""
        from django.db import transaction
        
        # Check if user is admin
        if not hasattr(request.user, 'role') or request.user.role != 'ADMIN':
            return Response(
                {"detail": "Only admin users can update deduction percentages"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            weight_entry = self.get_object()
            
            # Get the deduction for this weight entry
            try:
                deduction = WeightBridgeDeduction.objects.get(weight_entry=weight_entry)
            except WeightBridgeDeduction.DoesNotExist:
                return Response(
                    {"detail": "No deduction found for this weight entry"},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            with transaction.atomic():
                # Update main deduction fields (admin only)
                for field in ['op_inop', 'hecto_litre_weight', 'variation', 
                              'variation_deduction_amount', 'tds_amount', 'cd1_percentage_amount',
                              'quality_deduction', 'bardana_deduction', 'bal_sauda']:
                    if field in request.data:
                        value = request.data[field]
                        # Convert numeric values to Decimal
                        if field != 'op_inop' and value is not None:
                            value = Decimal(str(value))
                        setattr(deduction, field, value)
                
                # Update protein deductions percentages and amounts
                if 'protein_deductions' in request.data:
                    for protein_data in request.data['protein_deductions']:
                        try:
                            protein_deduction = ProteinDeduction.objects.get(
                                id=protein_data['id'],
                                deduction=deduction
                            )
                            protein_deduction.deduction_percentage = Decimal(str(protein_data['deduction_percentage']))
                            # Update no_of_bags if provided and user is admin
                            if 'no_of_bags' in protein_data and request.user.role == 'ADMIN':
                                protein_deduction.no_of_bags = int(protein_data['no_of_bags'])
                            # Update deduction_amount if provided
                            if 'deduction_amount' in protein_data:
                                protein_deduction.deduction_amount = Decimal(str(protein_data['deduction_amount']))
                            protein_deduction.save()
                        except (ProteinDeduction.DoesNotExist, KeyError):
                            continue
                
                # Update moisture deductions percentages and amounts
                if 'moisture_deductions' in request.data:
                    for moisture_data in request.data['moisture_deductions']:
                        try:
                            moisture_deduction = MoistureDeduction.objects.get(
                                id=moisture_data['id'],
                                deduction=deduction
                            )
                            moisture_deduction.deduction_percentage = Decimal(str(moisture_data['deduction_percentage']))
                            # Update no_of_bags if provided and user is admin
                            if 'no_of_bags' in moisture_data and request.user.role == 'ADMIN':
                                moisture_deduction.no_of_bags = int(moisture_data['no_of_bags'])
                            # Update deduction_amount if provided
                            if 'deduction_amount' in moisture_data:
                                moisture_deduction.deduction_amount = Decimal(str(moisture_data['deduction_amount']))
                            moisture_deduction.save()
                        except (MoistureDeduction.DoesNotExist, KeyError):
                            continue
                
                # Update extra deductions percentages and amounts
                if 'extra_deductions' in request.data:
                    for extra_data in request.data['extra_deductions']:
                        try:
                            # Check if this is an update (has valid ID) or create (no ID or empty ID)
                            extra_id = extra_data.get('id', '')
                            if extra_id:
                                # Update existing extra deduction
                                extra_deduction = ExtraDeduction.objects.get(
                                    id=extra_id,
                                    deduction=deduction
                                )
                                extra_deduction.deduction_percentage = Decimal(str(extra_data.get('deduction_percentage', 0)))
                                # Update no_of_bags if provided and user is admin
                                if 'no_of_bags' in extra_data and request.user.role == 'ADMIN':
                                    extra_deduction.no_of_bags = int(extra_data['no_of_bags'])
                                # Update remark if provided
                                if 'remark' in extra_data:
                                    extra_deduction.remark = extra_data['remark']
                                # Update deduction_amount if provided
                                if 'deduction_amount' in extra_data:
                                    extra_deduction.deduction_amount = Decimal(str(extra_data['deduction_amount']))
                                extra_deduction.save()
                            else:
                                # Create new extra deduction
                                ExtraDeduction.objects.create(
                                    deduction=deduction,
                                    remark=extra_data.get('remark', ''),
                                    deduction_percentage=Decimal(str(extra_data.get('deduction_percentage', 0))),
                                    no_of_bags=int(extra_data.get('no_of_bags', 0))
                                )
                        except (ExtraDeduction.DoesNotExist, KeyError):
                            continue
                
                # Note: bill_extra is auto-calculated, not manually set
                # op_inop is already handled in the loop above
                
                # Recalculate total deduction after updating percentages
                deduction.calculate_total_deduction()
                deduction.save()
                
                # Update QA status to true since admin has completed the QA process
                weight_entry.qa_status = True
                weight_entry.save()
            
            # Return updated deduction details
            response_serializer = WeightBridgeDeductionSerializer(deduction)
            return Response({
                "message": "Deduction updated successfully",
                "deduction": response_serializer.data
            })
                
        except Exception as e:
            return Response(
                {"detail": f"Error updating deduction: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def without_deductions(self, request):
        """Get weight bridge entries that don't have deductions yet."""
        entries_with_deductions = WeightBridgeDeduction.objects.values_list('weight_entry_id', flat=True)
        queryset = self.get_queryset().exclude(weight_entry_id__in=entries_with_deductions)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def today_vehicles(self, request):
        """Get all vehicle numbers that came today."""
        today = timezone.now().date()
        
        # Get all vehicle numbers from today's entries
        today_vehicles = self.get_queryset().filter(
            entry_time__date=today
        ).values_list('vehicle_no', flat=True).distinct()
        
        return Response({
            'date': today.isoformat(),
            'vehicle_count': len(today_vehicles),
            'vehicles': list(today_vehicles)
        })
    
    @action(detail=False, methods=['get'])
    def vehicle_details(self, request):
        """Get detailed information for a specific vehicle number."""
        vehicle_no = request.query_params.get('vehicle_no')
        
        if not vehicle_no:
            return Response(
                {"error": "vehicle_no parameter is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get all entries for this vehicle number
        vehicle_entries = self.get_queryset().filter(vehicle_no=vehicle_no).order_by('-entry_time')
        
        if not vehicle_entries.exists():
            return Response(
                {"error": f"No entries found for vehicle number: {vehicle_no}"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Prepare detailed information
        vehicle_details = []
        
        for entry in vehicle_entries:
            detail = {
                'weight_entry_id': entry.weight_entry_id,
                'vehicle_no': entry.vehicle_no,
                'tare_weight': float(entry.tare_weight),
                'gross_weight': float(entry.gross_weight),
                'net_weight': float(entry.net_weight),
                'bill_weight': float(entry.bill_weight),
                'supplier': {
                    'name': entry.supplier.name,
                    'license_no': entry.supplier.license_no,
                    'mandi_samiti_name': entry.supplier.mandi_samiti_name or '',
                },
                'bag_quantity': entry.bag_quantity,
                'rate': float(entry.rate),
                'total_amount': float(entry.total_amt),
                'po_no': entry.po_no,
                'bill_no': entry.bill_no,
                'entry_time': entry.entry_time.isoformat(),
                'created_at': entry.created_at.isoformat()
            }
            
            # Try to get deduction information if available
            try:
                deduction = WeightBridgeDeduction.objects.get(weight_entry=entry)
                detail['deduction'] = {
                    'deduction_id': deduction.deduction_id,
                    'total_deduction_amount': float(deduction.total_deduction_amount),
                    'op_inop': deduction.op_inop,
                    'hecto_litre_weight': float(deduction.hecto_litre_weight) if deduction.hecto_litre_weight else None,
                    'dalali_amount': float(deduction.dalali_amount),
                    'labour_amount': float(deduction.labour_amount),
                    'tds_amount': float(deduction.tds_amount),
                    'cd1_percentage_amount': float(deduction.cd1_percentage_amount),
                }
            except WeightBridgeDeduction.DoesNotExist:
                detail['deduction'] = None
            
            vehicle_details.append(detail)
        
        return Response({
            'vehicle_no': vehicle_no,
            'total_entries': len(vehicle_details),
            'entries': vehicle_details
        })
    
    @action(detail=False, methods=['get'])
    def qa_panel(self, request):
        """Get weight bridge entries for QA panel (truckout=True)."""
        # Get entries that are trucked out
        qa_entries = WeightBridgeEntry.objects.filter(
            truckout=True
        ).select_related('supplier').order_by('-entry_time')
        
        # Apply filters if provided
        vehicle_no = request.query_params.get('vehicle_no')
        if vehicle_no:
            qa_entries = qa_entries.filter(vehicle_no__icontains=vehicle_no)
        
        supplier_id = request.query_params.get('supplier')
        if supplier_id:
            qa_entries = qa_entries.filter(supplier_id=supplier_id)
        
        po_no = request.query_params.get('po_no')
        if po_no:
            qa_entries = qa_entries.filter(po_no__icontains=po_no)
        
        date_from = request.query_params.get('date_from')
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                qa_entries = qa_entries.filter(entry_time__date__gte=date_from)
            except ValueError:
                return Response(
                    {"error": "Invalid date_from format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        date_to = request.query_params.get('date_to')
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                qa_entries = qa_entries.filter(entry_time__date__lte=date_to)
            except ValueError:
                return Response(
                    {"error": "Invalid date_to format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Apply search filter if provided
        search = request.query_params.get('search')
        if search:
            qa_entries = qa_entries.filter(
                Q(vehicle_no__icontains=search) |
                Q(supplier__name__icontains=search) |
                Q(po_no__icontains=search) |
                Q(bill_no__icontains=search) |
                Q(supplier__license_no__icontains=search)
            )
        
        # Paginate results
        page = self.paginate_queryset(qa_entries)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(qa_entries, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['patch'])
    def update_qa_status(self, request, pk=None):
        """Update QA status for a weight bridge entry."""
        try:
            entry = self.get_object()
            qa_status = request.data.get('qa_status')
            
            if qa_status is None:
                return Response(
                    {"error": "qa_status field is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not isinstance(qa_status, bool):
                return Response(
                    {"error": "qa_status must be a boolean value"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Only allow updating QA status for entries that are trucked out
            if not entry.truckout:
                return Response(
                    {"error": "QA status can only be updated for trucked out entries"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            entry.qa_status = qa_status
            entry.save()
            
            serializer = self.get_serializer(entry)
            return Response(serializer.data)
            
        except Exception as e:
            return Response(
                {"error": f"Failed to update QA status: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def truckout_entries(self, request):
        """Get all weight bridge entries where trucks have left (truckout=True)."""
        # Get all entries where truckout=True
        truckout_entries = self.get_queryset().filter(
            truckout=True
        ).select_related('supplier').order_by('-entry_time')
        
        # Apply filters if provided
        vehicle_no = request.query_params.get('vehicle_no')
        if vehicle_no:
            truckout_entries = truckout_entries.filter(vehicle_no__icontains=vehicle_no)
        
        supplier_id = request.query_params.get('supplier')
        if supplier_id:
            truckout_entries = truckout_entries.filter(supplier_id=supplier_id)
        
        po_no = request.query_params.get('po_no')
        if po_no:
            truckout_entries = truckout_entries.filter(po_no__icontains=po_no)
        
        date_from = request.query_params.get('date_from')
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                truckout_entries = truckout_entries.filter(entry_time__date__gte=date_from)
            except ValueError:
                return Response(
                    {"error": "Invalid date_from format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        date_to = request.query_params.get('date_to')
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                truckout_entries = truckout_entries.filter(entry_time__date__lte=date_to)
            except ValueError:
                return Response(
                    {"error": "Invalid date_to format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Apply search filter if provided
        search = request.query_params.get('search')
        if search:
            truckout_entries = truckout_entries.filter(
                Q(vehicle_no__icontains=search) |
                Q(supplier__name__icontains=search) |
                Q(po_no__icontains=search) |
                Q(bill_no__icontains=search) |
                Q(supplier__license_no__icontains=search)
            )
        
        # Paginate results
        page = self.paginate_queryset(truckout_entries)
        if page is not None:
            entries_data = []
            for entry in page:
                entry_data = {
                    'weight_entry_id': entry.weight_entry_id,
                    'vehicle_no': entry.vehicle_no,
                    'gross_weight': float(entry.gross_weight),
                    'tare_weight': float(entry.tare_weight),
                    'net_weight': float(entry.net_weight),
                    'bill_weight': float(entry.bill_weight),
                    'supplier': {
                        'supplier_id': entry.supplier.supplier_id,
                        'name': entry.supplier.name,
                        'license_no': entry.supplier.license_no,
                        'gst_no': entry.supplier.gst_no,
                    },
                    'entry_time': entry.entry_time.isoformat(),
                    'truckout_time': entry.updated_at.isoformat(),
                    'bag_quantity': entry.bag_quantity,
                    'rate': float(entry.rate),
                    'total_amount': float(entry.total_amt),
                    'po_no': entry.po_no,
                    'bill_no': entry.bill_no,
                    'created_at': entry.created_at.isoformat(),
                }
                
                # Try to get deduction information if available
                try:
                    deduction = WeightBridgeDeduction.objects.get(weight_entry=entry)
                    entry_data['deduction'] = {
                        'deduction_id': deduction.deduction_id,
                        'total_deduction_amount': float(deduction.total_deduction_amount),
                        'op_inop': deduction.op_inop,
                    }
                except WeightBridgeDeduction.DoesNotExist:
                    entry_data['deduction'] = None
                
                entries_data.append(entry_data)
            
            return self.get_paginated_response(entries_data)
        
        # If no pagination, return all results
        entries_data = []
        for entry in truckout_entries:
            entry_data = {
                'weight_entry_id': entry.weight_entry_id,
                'vehicle_no': entry.vehicle_no,
                'gross_weight': float(entry.gross_weight),
                'tare_weight': float(entry.tare_weight),
                'net_weight': float(entry.net_weight),
                'bill_weight': float(entry.bill_weight),
                'supplier': {
                    'supplier_id': entry.supplier.supplier_id,
                    'name': entry.supplier.name,
                    'license_no': entry.supplier.license_no,
                    'gst_no': entry.supplier.gst_no,
                },
                'entry_time': entry.entry_time.isoformat(),
                'truckout_time': entry.updated_at.isoformat(),
                'bag_quantity': entry.bag_quantity,
                'rate': float(entry.rate),
                'total_amount': float(entry.total_amt),
                'po_no': entry.po_no,
                'bill_no': entry.bill_no,
                
                'created_at': entry.created_at.isoformat(),
            }
            
            # Try to get deduction information if available
            try:
                deduction = WeightBridgeDeduction.objects.get(weight_entry=entry)
                entry_data['deduction'] = {
                    'deduction_id': deduction.deduction_id,
                    'total_deduction_amount': float(deduction.total_deduction_amount),
                    'op_inop': deduction.op_inop,
                }
            except WeightBridgeDeduction.DoesNotExist:
                entry_data['deduction'] = None
            
            entries_data.append(entry_data)
        
        return Response({
            'count': len(entries_data),
            'results': entries_data
        })

    @action(detail=False, methods=['get'])
    def today_summary(self, request):
        """Get detailed summary of all today's weight bridge entries with required fields."""
        today = timezone.now().date()
        
        # Get all today's entries
        today_entries = self.get_queryset().filter(
            entry_time__date=today
        ).select_related('supplier').order_by('-entry_time')
        
        if not today_entries.exists():
            return Response({
                'date': today.isoformat(),
                'message': 'No entries found for today',
                'entries': []
            })
        
        # Prepare summary with required fields
        entries_summary = []
        
        for entry in today_entries:
            summary = {
                'vehicle_no': entry.vehicle_no,
                'tare_weight': float(entry.tare_weight),
                'net_weight': float(entry.net_weight),
                'bill_weight': float(entry.bill_weight),
                'supplier': entry.supplier.name,
                'bag_quantity': entry.bag_quantity,
                'mandi_samiti_name': entry.supplier.mandi_samiti_name or '',
                'supplier_license_no': entry.supplier.license_no,
                'rate': float(entry.rate),
                'total_amount': float(entry.total_amt),
                'po_no': entry.po_no,
                'bill_no': entry.bill_no,
                
                'entry_time': entry.entry_time.strftime('%Y-%m-%d %H:%M:%S'),
                'weight_entry_id': str(entry.weight_entry_id)
            }
            
            entries_summary.append(summary)
        
        return Response({
            'date': today.isoformat(),
            'total_entries': len(entries_summary),
            'entries': entries_summary
        })
    
    @action(detail=False, methods=['post'])
    def truck_out(self, request):
        """Mark a truck as out and set tare weight."""
        vehicle_no = request.data.get('vehicle_no')
        tare_weight = request.data.get('tare_weight')
        
        if not vehicle_no:
            return Response(
                {"error": "vehicle_no is required in request body"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tare_weight is None:
            return Response(
                {"error": "tare_weight is required in request body"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Get the most recent entry for this vehicle that is not marked as out
            weight_entry = self.get_queryset().filter(
                vehicle_no=vehicle_no,
                truckout=False
            ).order_by('-entry_time').first()
            
            if not weight_entry:
                return Response(
                    {"error": f"No active entry found for vehicle {vehicle_no} or truck is already marked as out"},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Set tare weight and mark as out
            weight_entry.tare_weight = Decimal(str(tare_weight))
            weight_entry.truckout = True
            weight_entry.save()  # This will auto-calculate net_weight
            
            serializer = self.get_serializer(weight_entry)
            return Response({
                "message": f"Truck {vehicle_no} marked as out with tare weight {tare_weight}",
                "weight_entry": serializer.data
            })
            
        except Exception as e:
            return Response(
                {"detail": f"Error marking truck as out: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def po_comparison(self, request):
        """Get PO comparison data grouped by purchase order."""
        try:
            # Get all weight bridge entries that have a PO number
            weight_entries = WeightBridgeEntry.objects.filter(
                po_no__isnull=False
            ).exclude(po_no='').select_related('supplier')
            
            # Check if detailed view is requested
            include_details = request.query_params.get('include_details', 'false').lower() == 'true'
            
            # If detailed view is requested, prefetch deduction data
            if include_details:
                weight_entries = weight_entries.prefetch_related(
                    'deduction__protein_deductions',
                    'deduction__moisture_deductions',
                    'deduction__bardana_deductions',
                    'deduction__extra_deductions'
                )
            
            # Apply filters
            supplier_id = request.query_params.get('supplier_id')
            if supplier_id:
                weight_entries = weight_entries.filter(supplier_id=supplier_id)
            
            date_from = request.query_params.get('date_from')
            if date_from:
                try:
                    date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                    weight_entries = weight_entries.filter(entry_time__date__gte=date_from)
                except ValueError:
                    return Response(
                        {"error": "Invalid date_from format. Use YYYY-MM-DD"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            date_to = request.query_params.get('date_to')
            if date_to:
                try:
                    date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                    weight_entries = weight_entries.filter(entry_time__date__lte=date_to)
                except ValueError:
                    return Response(
                        {"error": "Invalid date_to format. Use YYYY-MM-DD"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Group by PO number
            po_groups = {}
            for entry in weight_entries:
                po_no = entry.po_no
                if po_no not in po_groups:
                    po_groups[po_no] = {
                        'entries': [],
                        'total_delivered_weight': Decimal('0.00'),
                        'total_delivered_amount': Decimal('0.00'),
                        'po_data': None
                    }
                
                po_groups[po_no]['entries'].append(entry)
                po_groups[po_no]['total_delivered_weight'] += entry.bill_weight or Decimal('0.00')
                po_groups[po_no]['total_delivered_amount'] += entry.total_amt or Decimal('0.00')
            
            # Get PO data for each group
            po_numbers = list(po_groups.keys())
            purchase_orders = PurchaseOrder.objects.filter(po_no__in=po_numbers)
            
            # Create response data
            comparison_data = []
            for po in purchase_orders:
                if po.po_no in po_groups:
                    group = po_groups[po.po_no]
                    
                    # Calculate completion percentage
                    completion_percentage = Decimal('0.00')
                    if po.total_quantity and po.total_quantity > 0:
                        completion_percentage = (group['total_delivered_weight'] / po.total_quantity) * 100
                    
                    # Get average rate from weight entries (fallback to PO rate if not available)
                    avg_rate = Decimal('0.00')
                    if group['entries']:
                        rates = [entry.rate for entry in group['entries'] if entry.rate and entry.rate > 0]
                        if rates:
                            avg_rate = sum(rates) / len(rates)
                        else:
                            # Try to get rate from PO order items
                            order_items = po.order_items.all()
                            if order_items:
                                avg_rate = sum(item.rate for item in order_items) / len(order_items)
                    
                    comparison_data.append({
                        'po_no': po.po_no,
                        'po_total_quantity': po.total_quantity,
                        'po_rate': avg_rate,
                        'status': po.status,
                        'supplier_name': po.supplier.name,
                        'po_date': po.po_date,
                        'total_delivered_weight': group['total_delivered_weight'],
                        'total_delivered_amount': group['total_delivered_amount'],
                        'weight_entries_count': len(group['entries']),
                        'completion_percentage': completion_percentage,
                        'weight_entries': group['entries']
                    })
            
            # Sort by PO date (newest first)
            comparison_data.sort(key=lambda x: x['po_date'], reverse=True)
            
            if include_details:
                serializer = POComparisonSerializer(comparison_data, many=True)
            else:
                # Remove weight_entries from summary data
                summary_data = []
                for item in comparison_data:
                    summary_item = {k: v for k, v in item.items() if k != 'weight_entries'}
                    summary_data.append(summary_item)
                serializer = POComparisonSummarySerializer(summary_data, many=True)
            
            return Response(serializer.data)
            
        except Exception as e:
            logger.error(f"Error in PO comparison: {str(e)}")
            return Response(
                {"error": f"Error generating PO comparison: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def all_with_deductions_and_po(self, request):
        """Get all weight bridge entries with deduction data and purchase order information."""
        try:
            # Get all weight bridge entries with related data
            queryset = WeightBridgeEntry.objects.select_related(
                'supplier'
            ).prefetch_related(
                'deduction__protein_deductions',
                'deduction__moisture_deductions', 
                'deduction__bardana_deductions',
                'deduction__extra_deductions'
            ).order_by('-entry_time')
            
            # Apply filters if provided
            vehicle_no = request.query_params.get('vehicle_no')
            if vehicle_no:
                queryset = queryset.filter(vehicle_no__icontains=vehicle_no)
            
            supplier_id = request.query_params.get('supplier_id')
            if supplier_id:
                queryset = queryset.filter(supplier_id=supplier_id)
            
            po_no = request.query_params.get('po_no')
            if po_no:
                queryset = queryset.filter(po_no__icontains=po_no)

            date_from = request.query_params.get('date_from')
            if date_from:
                try:
                    date_from_naive = datetime.strptime(date_from, '%Y-%m-%d')
                    date_from_aware = timezone.make_aware(date_from_naive, timezone.get_current_timezone())
                    queryset = queryset.filter(entry_time__gte=date_from_aware)
                except ValueError:
                    return Response(
                        {"error": "Invalid date_from format. Use YYYY-MM-DD"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            date_to = request.query_params.get('date_to')
            if date_to:
                try:
                    date_to_naive = datetime.strptime(date_to, '%Y-%m-%d')
                    date_to_aware = timezone.make_aware(date_to_naive, timezone.get_current_timezone())
                    # Add one day and subtract one microsecond to include the entire day
                    date_to_end = date_to_aware + timedelta(days=1) - timedelta(microseconds=1)
                    queryset = queryset.filter(entry_time__lte=date_to_end)
                except ValueError:
                    return Response(
                        {"error": "Invalid date_to format. Use YYYY-MM-DD"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            truckout_status = request.query_params.get('truckout')
            if truckout_status is not None:
                if truckout_status.lower() == 'true':
                    queryset = queryset.filter(truckout=True)
                elif truckout_status.lower() == 'false':
                    queryset = queryset.filter(truckout=False)
            
            qa_status = request.query_params.get('qa_status')
            if qa_status is not None:
                if qa_status.lower() == 'true':
                    queryset = queryset.filter(qa_status=True)
                elif qa_status.lower() == 'false':
                    queryset = queryset.filter(qa_status=False)
            
            # Apply search filter if provided
            search = request.query_params.get('search')
            if search:
                queryset = queryset.filter(
                    Q(vehicle_no__icontains=search) |
                    Q(supplier__name__icontains=search) |
                    Q(po_no__icontains=search) |
                    Q(bill_no__icontains=search) |
                    Q(supplier__license_no__icontains=search)
                )
            
            # Get unique PO numbers from the queryset
            po_numbers = list(queryset.values_list('po_no', flat=True).distinct())
            po_numbers = [po for po in po_numbers if po]  # Remove None/empty values
            
            # Get purchase order data
            purchase_orders = {}
            if po_numbers:
                pos = PurchaseOrder.objects.filter(po_no__in=po_numbers).select_related('supplier', 'created_by')
                for po in pos:
                    # Get broker name from created_by user if they are a broker
                    broker_name = None
                    if po.created_by and po.created_by.role == 'BROKER':
                        broker_name = po.created_by.name
                    
                    purchase_orders[po.po_no] = {
                        'po_id': str(po.po_id),
                        'po_no': po.po_no,
                        'po_date': po.po_date.isoformat() if po.po_date else None,
                        'delivery_date': po.delivery_date.isoformat() if po.delivery_date else None,
                        'status': po.status,
                        'status': po.status,
                        'total_quantity': float(po.total_quantity) if po.total_quantity else 0.0,
                        'total_amount': float(po.total_amount) if po.total_amount else 0.0,
                        'supplier_name': po.supplier.name if po.supplier else None,
                        'created_by': po.created_by.username if po.created_by else None,
                        'broker_name': broker_name,
                        'order_items': []
                    }
                    
                    # Get order items for rate calculation
                    order_items = po.order_items.select_related('product').all()
                    for item in order_items:
                        purchase_orders[po.po_no]['order_items'].append({
                            'product_name': item.product.name if item.product else None,
                            'quantity': float(item.quantity) if item.quantity else 0.0,
                            'rate': float(item.rate) if item.rate else 0.0,
                            'total_value': float(item.total_value) if item.total_value else 0.0
                        })
            
            # Prepare response data
            entries_data = []
            for entry in queryset:
                # Get PO rate from order items or fallback to entry rate
                po_rate = entry.rate  # Default fallback
                if entry.po_no and entry.po_no in purchase_orders:
                    po_data = purchase_orders[entry.po_no]
                    # Get rate from first order item
                    if po_data['order_items']:
                        po_rate = po_data['order_items'][0]['rate']
                
                entry_data = {
                    'weight_entry_id': str(entry.weight_entry_id),
                    'vehicle_no': entry.vehicle_no,
                    'gross_weight': float(entry.gross_weight),
                    'tare_weight': float(entry.tare_weight),
                    'net_weight': float(entry.net_weight),
                    'bill_weight': float(entry.bill_weight),
                    'bill_amount': float(entry.bill_amount),
                    'total_amt': float(entry.total_amt),
                    'bag_quantity': entry.bag_quantity,
                    'rate': float(entry.rate),
                    'po_no': entry.po_no,
                    'bill_no': entry.bill_no,
                    'truckout': entry.truckout,
                    'qa_status': entry.qa_status,
                    'delivery_type': entry.delivery_type,
                    'order': entry.order,
                    'entry_time': entry.entry_time.isoformat(),
                    'created_at': entry.created_at.isoformat(),
                    'updated_at': entry.updated_at.isoformat(),
                    'supplier': {
                        'supplier_id': str(entry.supplier.supplier_id),
                        'name': entry.supplier.name,
                        'license_no': entry.supplier.license_no,
                        'gst_no': entry.supplier.gst_no,
                        'mandi_samiti_name': entry.supplier.mandi_samiti_name or '',
                    },
                    'purchase_order': purchase_orders.get(entry.po_no, None),
                    'po_rate': float(po_rate),
                    'deduction': None
                }
                
                # Get deduction data if available
                try:
                    deduction = entry.deduction
                    if deduction:
                        deduction_data = {
                            'deduction_id': str(deduction.deduction_id),
                            'op_inop': deduction.op_inop,
                            'hecto_litre_weight': float(deduction.hecto_litre_weight) if deduction.hecto_litre_weight else None,
                            'dalali_amount': float(deduction.dalali_amount),
                            'variation': float(deduction.variation),
                            'variation_deduction_amount': float(deduction.variation_deduction_amount),
                            'labour_amount': float(deduction.labour_amount),
                            'tds_amount': float(deduction.tds_amount),
                            'cd1_percentage_amount': float(deduction.cd1_percentage_amount),
                            'quality_deduction': float(deduction.quality_deduction),
                            'bardana_deduction': float(deduction.bardana_deduction),
                            'bal_sauda': float(deduction.bal_sauda),
                            'bill_extra': float(deduction.bill_extra),
                            'bank_commission': float(deduction.bank_commission),
                            'total_deduction_amount': float(deduction.total_deduction_amount),
                            'created_at': deduction.created_at.isoformat(),
                            'updated_at': deduction.updated_at.isoformat(),
                            'protein_deductions': [],
                            'moisture_deductions': [],
                            'bardana_deductions': [],
                            'extra_deductions': []
                        }
                        
                        # Add protein deductions
                        for protein in deduction.protein_deductions.all():
                            deduction_data['protein_deductions'].append({
                                'id': str(protein.id),
                                'stack_no': protein.stack_no,
                                'protein_percentage': float(protein.protein_percentage),
                                'deduction_percentage': float(protein.deduction_percentage),
                                'no_of_bags': protein.no_of_bags,
                                'deduction_amount': float(protein.deduction_amount),
                                'remark': protein.remark,
                                'created_at': protein.created_at.isoformat()
                            })
                        
                        # Add moisture deductions
                        for moisture in deduction.moisture_deductions.all():
                            deduction_data['moisture_deductions'].append({
                                'id': str(moisture.id),
                                'stack_no': moisture.stack_no,
                                'moisture_percentage': float(moisture.moisture_percentage),
                                'deduction_percentage': float(moisture.deduction_percentage),
                                'no_of_bags': moisture.no_of_bags,
                                'deduction_amount': float(moisture.deduction_amount),
                                'remark': moisture.remark,
                                'created_at': moisture.created_at.isoformat()
                            })
                        
                        # Add bardana deductions
                        for bardana in deduction.bardana_deductions.all():
                            deduction_data['bardana_deductions'].append({
                                'id': str(bardana.id),
                                'number_of_bags': bardana.number_of_bags,
                                'bag_type': bardana.bag_type,
                                'quality': bardana.quality,
                                'deduction_amount': float(bardana.deduction_amount),
                                'remark': bardana.remark,
                                'created_at': bardana.created_at.isoformat()
                            })
                        
                        # Add extra deductions
                        for extra in deduction.extra_deductions.all():
                            deduction_data['extra_deductions'].append({
                                'id': str(extra.id),
                                'remark': extra.remark,
                                'deduction_percentage': float(extra.deduction_percentage),
                                'no_of_bags': extra.no_of_bags,
                                'deduction_amount': float(extra.deduction_amount),
                                'created_at': extra.created_at.isoformat()
                            })
                        
                        entry_data['deduction'] = deduction_data
                        
                except WeightBridgeDeduction.DoesNotExist:
                    entry_data['deduction'] = None
                
                entries_data.append(entry_data)
            
            # Paginate results
            page = self.paginate_queryset(entries_data)
            if page is not None:
                return self.get_paginated_response(page)
            
            return Response({
                'count': len(entries_data),
                'results': entries_data
            })

        except Exception as e:
            logger.error(f"Error in all_with_deductions_and_po: {str(e)}")
            return Response(
                {"error": f"Error retrieving data: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def broker_deductions(self, request):
        """Get deduction data for broker view with renamed fields (D1-D9)."""
        try:
            # Check if user is a broker
            if request.user.role != 'BROKER':
                return Response(
                    {"error": "Only brokers can access this endpoint"},
                    status=status.HTTP_403_FORBIDDEN
                )

            # Get PO numbers created by this broker
            broker_po_numbers = PurchaseOrder.objects.filter(
                created_by=request.user
            ).values_list('po_no', flat=True)

            # Get weight bridge entries with related data, filtered by broker's POs
            queryset = WeightBridgeEntry.objects.select_related(
                'supplier'
            ).prefetch_related(
                'deduction__bardana_deductions'
            ).filter(
                deduction__isnull=False,  # Only entries with deductions
                po_no__in=broker_po_numbers  # Only POs created by this broker
            ).order_by('-entry_time')

            # Apply filters if provided
            vehicle_no = request.query_params.get('vehicle_no')
            if vehicle_no:
                queryset = queryset.filter(vehicle_no__icontains=vehicle_no)

            supplier_id = request.query_params.get('supplier_id')
            if supplier_id:
                queryset = queryset.filter(supplier_id=supplier_id)

            po_no = request.query_params.get('po_no')
            if po_no:
                queryset = queryset.filter(po_no__icontains=po_no)

            date_from = request.query_params.get('date_from')
            if date_from:
                try:
                    date_from_naive = datetime.strptime(date_from, '%Y-%m-%d')
                    date_from_aware = timezone.make_aware(date_from_naive, timezone.get_current_timezone())
                    queryset = queryset.filter(entry_time__gte=date_from_aware)
                except ValueError:
                    return Response(
                        {"error": "Invalid date_from format. Use YYYY-MM-DD"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            date_to = request.query_params.get('date_to')
            if date_to:
                try:
                    date_to_naive = datetime.strptime(date_to, '%Y-%m-%d')
                    date_to_aware = timezone.make_aware(date_to_naive, timezone.get_current_timezone())
                    # Add one day and subtract one microsecond to include the entire day
                    date_to_end = date_to_aware + timedelta(days=1) - timedelta(microseconds=1)
                    queryset = queryset.filter(entry_time__lte=date_to_end)
                except ValueError:
                    return Response(
                        {"error": "Invalid date_to format. Use YYYY-MM-DD"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            # Get unique PO numbers from the queryset
            po_numbers = list(queryset.values_list('po_no', flat=True).distinct())
            po_numbers = [po for po in po_numbers if po]  # Remove None/empty values

            # Get purchase order data
            purchase_orders = {}
            if po_numbers:
                pos = PurchaseOrder.objects.filter(po_no__in=po_numbers).select_related('supplier', 'created_by')
                for po in pos:
                    purchase_orders[po.po_no] = {
                        'po_date': po.po_date.isoformat() if po.po_date else None,
                        'delivery_date': po.delivery_date.isoformat() if po.delivery_date else None,
                    }

            # Prepare response data with only required fields
            entries_data = []
            for entry in queryset:
                # Get PO date from purchase order
                po_date = None
                delivery_date = None
                if entry.po_no and entry.po_no in purchase_orders:
                    po_data = purchase_orders[entry.po_no]
                    po_date = po_data['po_date']
                    delivery_date = po_data['delivery_date']

                entry_data = {
                    'po_number': entry.po_no,
                    'supplier_name': entry.supplier.name,
                    'po_date': po_date,
                    'receive_date': entry.entry_time.date().isoformat() if entry.entry_time else None,
                    # Renamed deduction fields
                    'd1': float(entry.deduction.dalali_amount) if entry.deduction else 0.0,  # Dalali
                    'd2': float(entry.deduction.quality_deduction) if entry.deduction else 0.0,  # Quality
                    'd3': float(entry.deduction.variation_deduction_amount) if entry.deduction else 0.0,  # Variation
                    'd4': float(entry.deduction.tds_amount) if entry.deduction else 0.0,  # TDS
                    'd5': float(entry.deduction.labour_amount) if entry.deduction else 0.0,  # Labour Charges
                    'd6': float(entry.deduction.bardana_deduction) if entry.deduction else 0.0,  # Bardana Deduction
                    'd7': float(entry.deduction.bill_extra) if entry.deduction else 0.0,  # Bill Extra
                    'd8': float(entry.deduction.cd1_percentage_amount) if entry.deduction else 0.0,  # CD
                    'd9': float(entry.deduction.bank_commission) if entry.deduction else 0.0,  # Bank Commission
                }

                entries_data.append(entry_data)

            # Paginate results
            page = self.paginate_queryset(entries_data)
            if page is not None:
                return self.get_paginated_response(page)

            return Response({
                'count': len(entries_data),
                'results': entries_data
            })

        except Exception as e:
            logger.error(f"Error in broker_deductions: {str(e)}")
            return Response(
                {"error": f"Error retrieving deduction data: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['patch'])
    def update_bal_sauda(self, request, pk=None):
        """Update bal sauda for a specific weight bridge entry."""
        try:
            # Get the weight bridge entry
            weight_entry = self.get_object()
            
            # Check if user is admin or accountant
            if request.user.role not in ['ADMIN', 'ACCOUNTANT']:
                return Response(
                    {"error": "Only admins and accountants can update bal sauda"},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # Get bal sauda value from request
            bal_sauda = request.data.get('bal_sauda')
            if bal_sauda is None:
                return Response(
                    {"error": "bal_sauda field is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            try:
                bal_sauda = Decimal(str(bal_sauda))
            except (ValueError, TypeError):
                return Response(
                    {"error": "bal_sauda must be a valid number"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get or create deduction record
            deduction, created = WeightBridgeDeduction.objects.get_or_create(
                weight_entry=weight_entry,
                defaults={
                    'op_inop': 'op',  # Default value
                    'hecto_litre_weight': None,
                    'dalali_amount': Decimal('0.00'),
                    'variation': Decimal('0.00'),
                    'variation_deduction_amount': Decimal('0.00'),
                    'labour_amount': Decimal('0.00'),
                    'tds_amount': Decimal('0.00'),
                    'cd1_percentage_amount': Decimal('0.00'),
                    'quality_deduction': Decimal('0.00'),
                    'bardana_deduction': Decimal('0.00'),
                    'bal_sauda': bal_sauda,
                    'bill_extra': Decimal('0.00'),
                    'total_deduction_amount': Decimal('0.00')
                }
            )
            
            if not created:
                # Update existing deduction
                deduction.bal_sauda = bal_sauda
                # Recalculate total deduction
                deduction.calculate_total_deduction()
                deduction.save()
            
            # Return updated deduction data
            response_serializer = WeightBridgeDeductionSerializer(deduction)
            return Response({
                "message": "Bal sauda updated successfully",
                "deduction": response_serializer.data
            })
            
        except WeightBridgeEntry.DoesNotExist:
            return Response(
                {"error": "Weight bridge entry not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error updating bal sauda: {str(e)}")
            return Response(
                {"error": f"Error updating bal sauda: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'])
    def bulk_update_op_inop(self, request):
        """Bulk update op_inop status for weight bridge entries based on entry IDs and status."""
        try:
            # Get the updates from request
            updates = request.data.get('updates', [])
            # updates format: [{"entry_id": "xxx", "op_inop": "op"/"inop"}, ...]

            if not updates:
                return Response(
                    {"error": "updates list is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            updated_count = 0
            errors = []

            for update_item in updates:
                entry_id = update_item.get('entry_id')
                op_inop = update_item.get('op_inop')

                if not entry_id or not op_inop:
                    errors.append(f"Missing entry_id or op_inop for item: {update_item}")
                    continue

                if op_inop not in ['op', 'inop']:
                    errors.append(f"Invalid op_inop value '{op_inop}' for entry {entry_id}")
                    continue

                try:
                    # Get the weight entry
                    weight_entry = WeightBridgeEntry.objects.get(weight_entry_id=entry_id)

                    # Check if deduction exists
                    if hasattr(weight_entry, 'deduction') and weight_entry.deduction:
                        # Update the deduction's op_inop status
                        weight_entry.deduction.op_inop = op_inop
                        weight_entry.deduction.save()
                        updated_count += 1
                    else:
                        errors.append(f"No deduction found for entry {entry_id}")

                except WeightBridgeEntry.DoesNotExist:
                    errors.append(f"Weight bridge entry not found: {entry_id}")
                except Exception as e:
                    errors.append(f"Error updating entry {entry_id}: {str(e)}")

            response_data = {
                "message": f"Successfully updated {updated_count} entries",
                "updated_count": updated_count,
            }

            if errors:
                response_data["errors"] = errors

            return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error in bulk update op_inop: {str(e)}")
            return Response(
                {"error": f"Error updating op_inop status: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DeductionConfigViewSet(viewsets.ModelViewSet):
    """ViewSet for deduction configuration."""
    
    queryset = DeductionConfig.objects.all()
    serializer_class = DeductionConfigSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['is_active']
    ordering_fields = ['labour_factor', 'created_at']
    ordering = ['-created_at']
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get only active deduction configurations."""
        queryset = self.get_queryset().filter(is_active=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        """Toggle the active status of a deduction configuration."""
        config = self.get_object()
        config.is_active = not config.is_active
        config.save()
        serializer = self.get_serializer(config)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get summary of deduction configurations."""
        queryset = self.get_queryset()
        
        summary = {
            'total_configs': queryset.count(),
            'active_configs': queryset.filter(is_active=True).count(),
            'inactive_configs': queryset.filter(is_active=False).count(),
            'latest_labour_factor': queryset.filter(is_active=True).order_by('-created_at').first().labour_factor if queryset.filter(is_active=True).exists() else None
        }
        
        return Response(summary)


class WeightBridgeDeductionViewSet(viewsets.ModelViewSet):
    """ViewSet for weight bridge deductions."""
    
    queryset = WeightBridgeDeduction.objects.all()
    serializer_class = WeightBridgeDeductionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['weight_entry__vehicle_no', 'weight_entry__supplier', 'op_inop', 'created_at']
    search_fields = ['weight_entry__vehicle_no', 'weight_entry__supplier__name']
    ordering_fields = ['created_at', 'total_deduction_amount']
    ordering = ['-created_at']
    
    def get_permissions(self):
        """Set permissions based on action."""
        if self.action in ['create', 'update', 'partial_update']:
            permission_classes = [IsAdminUser]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
    
    def get_serializer_class(self):
        """Return appropriate serializer class based on action."""
        if self.action == 'create':
            return DeductionCreateSerializer
        elif self.action == 'list':
            return DeductionSummarySerializer
        elif self.action == 'retrieve':
            return AllDeductionsSerializer
        elif self.action == 'operator_view':
            return OperatorDeductionSerializer
        elif self.action == 'operator_set':
            return OperatorDeductionInputSerializer
        elif self.action == 'operator_create':
            return OperatorCreateDeductionSerializer
        elif self.action == 'admin_create':
            return OperatorCreateDeductionSerializer  # Reuse the same serializer but handle differently
        elif self.action == 'admin_update':
            return AdminDeductionUpdateSerializer
        elif self.action == 'all_deductions':
            return AllDeductionsSerializer
        return WeightBridgeDeductionSerializer
    
    @action(detail=True, methods=['get'])
    def operator_view(self, request, pk=None):
        """Get deduction details for weight bridge operators (excludes deduction amounts/percentages)."""
        try:
            deduction = self.get_object()
            serializer = OperatorDeductionSerializer(deduction)
            return Response(serializer.data)
        except WeightBridgeDeduction.DoesNotExist:
            return Response(
                {"detail": "Deduction not found"},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post', 'patch'])
    def operator_set(self, request, pk=None):
        """Set deduction details by weight bridge operators (excludes financial calculations)."""
        try:
            deduction = self.get_object()
            serializer = OperatorDeductionInputSerializer(deduction, data=request.data, partial=True)
            
            if serializer.is_valid():
                # Update main deduction fields
                
                deduction.hecto_litre_weight = serializer.validated_data.get('hecto_litre_weight', deduction.hecto_litre_weight)
                deduction.save()
                
                # Handle protein deductions
                if 'protein_deductions' in serializer.validated_data:
                    # Clear existing protein deductions
                    deduction.protein_deductions.all().delete()
                    # Create new ones
                    for protein_data in serializer.validated_data['protein_deductions']:
                        protein_data['deduction'] = deduction
                        ProteinDeduction.objects.create(**protein_data)
                
                # Handle moisture deductions
                if 'moisture_deductions' in serializer.validated_data:
                    # Clear existing moisture deductions
                    deduction.moisture_deductions.all().delete()
                    # Create new ones
                    for moisture_data in serializer.validated_data['moisture_deductions']:
                        moisture_data['deduction'] = deduction
                        MoistureDeduction.objects.create(**moisture_data)
                
                # Handle bardana deductions
                if 'bardana_deductions' in serializer.validated_data:
                    # Clear existing bardana deductions
                    deduction.bardana_deductions.all().delete()
                    # Create new ones
                    for bardana_data in serializer.validated_data['bardana_deductions']:
                        bardana_data['deduction'] = deduction
                        BardanaDeduction.objects.create(**bardana_data)
                
                # Handle extra deductions
                if 'extra_deductions' in serializer.validated_data:
                    # Clear existing extra deductions
                    deduction.extra_deductions.all().delete()
                    # Create new ones
                    for extra_data in serializer.validated_data['extra_deductions']:
                        extra_data['deduction'] = deduction
                        ExtraDeduction.objects.create(**extra_data)
                
                # Return updated deduction details
                response_serializer = OperatorDeductionSerializer(deduction)
                return Response({
                    "message": "Deduction details updated successfully",
                    "deduction": response_serializer.data
                })
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                
        except WeightBridgeDeduction.DoesNotExist:
            return Response(
                {"detail": "Deduction not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {"detail": f"Error updating deduction: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def admin_create(self, request):
        """Create deduction by weight bridge entry ID - admin endpoint with deduction percentages."""
        # Check if user is admin
        if not hasattr(request.user, 'role') or request.user.role != 'ADMIN':
            return Response(
                {"detail": "Only admin users can create deductions with percentages"},
                status=status.HTTP_403_FORBIDDEN
            )
            
        try:
            # Import the AdminCreateDeductionSerializer
            from .serializers import AdminCreateDeductionSerializer
            import logging
            logger = logging.getLogger(__name__)
            
            # Debug logging
            logger.info(f"Admin create deduction request data: {request.data}")
            
            serializer = AdminCreateDeductionSerializer(data=request.data)
            
            if serializer.is_valid():
                logger.info(f"AdminCreateDeductionSerializer validation successful: {serializer.validated_data}")
                # Get the weight bridge entry
                weight_entry = WeightBridgeEntry.objects.get(
                    weight_entry_id=serializer.validated_data['weight_entry_id']
                )
                
                # Check if deduction already exists for this weight entry
                if WeightBridgeDeduction.objects.filter(weight_entry=weight_entry).exists():
                    return Response(
                        {"detail": "Deduction already exists for this weight entry"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Create the main deduction with admin-provided values
                deduction_data = {
                    'weight_entry': weight_entry,
                    'op_inop': serializer.validated_data.get('op_inop'),  # No default - will be None if not provided
                    'hecto_litre_weight': None  # Default to None
                }
                
                deduction = WeightBridgeDeduction.objects.create(**deduction_data)
                
                # Create protein deductions with admin-provided deduction_percentage
                if 'protein_deductions' in serializer.validated_data:
                    logger.info(f"Creating protein deductions: {serializer.validated_data['protein_deductions']}")
                    for protein_data in serializer.validated_data['protein_deductions']:
                        protein_data['deduction'] = deduction
                        
                        logger.info(f"Processing protein data before processing: {protein_data}")
                        
                        # Admin can set deduction_percentage, convert to deduction_amount
                        if 'deduction_percentage' in protein_data:
                            bill_weight = weight_entry.bill_weight or Decimal('0.00')
                            deduction_percentage = Decimal(str(protein_data['deduction_percentage']))
                            protein_data['deduction_amount'] = (bill_weight * deduction_percentage) / Decimal('100.00')
                            # Keep the deduction_percentage in the record
                        else:
                            protein_data['deduction_percentage'] = Decimal('0.00')
                            protein_data['deduction_amount'] = Decimal('0.00')
                        
                        # Ensure no_of_bags is set
                        if 'no_of_bags' not in protein_data:
                            protein_data['no_of_bags'] = 0
                        
                        logger.info(f"Creating protein deduction with data: {protein_data}")
                        created_protein = ProteinDeduction.objects.create(**protein_data)
                        logger.info(f"Created protein deduction: ID={created_protein.id}, deduction_percentage={created_protein.deduction_percentage}, no_of_bags={created_protein.no_of_bags}")
                
                # Create moisture deductions with admin-provided deduction_percentage
                if 'moisture_deductions' in serializer.validated_data:
                    logger.info(f"Creating moisture deductions: {serializer.validated_data['moisture_deductions']}")
                    for moisture_data in serializer.validated_data['moisture_deductions']:
                        moisture_data['deduction'] = deduction
                        
                        logger.info(f"Processing moisture data before processing: {moisture_data}")
                        
                        # Admin can set deduction_percentage, convert to deduction_amount
                        if 'deduction_percentage' in moisture_data:
                            bill_weight = weight_entry.bill_weight or Decimal('0.00')
                            deduction_percentage = Decimal(str(moisture_data['deduction_percentage']))
                            moisture_data['deduction_amount'] = (bill_weight * deduction_percentage) / Decimal('100.00')
                            # Keep the deduction_percentage in the record
                        else:
                            moisture_data['deduction_percentage'] = Decimal('0.00')
                            moisture_data['deduction_amount'] = Decimal('0.00')
                        
                        # Ensure no_of_bags is set
                        if 'no_of_bags' not in moisture_data:
                            moisture_data['no_of_bags'] = 0
                        
                        logger.info(f"Creating moisture deduction with data: {moisture_data}")
                        created_moisture = MoistureDeduction.objects.create(**moisture_data)
                        logger.info(f"Created moisture deduction: ID={created_moisture.id}, deduction_percentage={created_moisture.deduction_percentage}, no_of_bags={created_moisture.no_of_bags}")
                
                # Create bardana deductions (no percentage calculation needed)
                if 'bardana_deductions' in serializer.validated_data:
                    for bardana_data in serializer.validated_data['bardana_deductions']:
                        bardana_data['deduction'] = deduction
                        BardanaDeduction.objects.create(**bardana_data)
                
                # Create extra deductions with admin-provided deduction_percentage
                if 'extra_deductions' in serializer.validated_data:
                    logger.info(f"Creating extra deductions: {serializer.validated_data['extra_deductions']}")
                    for extra_data in serializer.validated_data['extra_deductions']:
                        extra_data['deduction'] = deduction
                        
                        logger.info(f"Processing extra data before processing: {extra_data}")
                        
                        # Admin can set deduction_percentage, convert to deduction_amount
                        if 'deduction_percentage' in extra_data:
                            bill_weight = weight_entry.bill_weight or Decimal('0.00')
                            deduction_percentage = Decimal(str(extra_data['deduction_percentage']))
                            extra_data['deduction_amount'] = (bill_weight * deduction_percentage) / Decimal('100.00')
                            # Keep the deduction_percentage in the record
                        else:
                            extra_data['deduction_percentage'] = Decimal('0.00')
                            extra_data['deduction_amount'] = Decimal('0.00')
                        
                        # Ensure no_of_bags is set
                        if 'no_of_bags' not in extra_data:
                            extra_data['no_of_bags'] = 0
                        
                        logger.info(f"Creating extra deduction with data: {extra_data}")
                        created_extra = ExtraDeduction.objects.create(**extra_data)
                        logger.info(f"Created extra deduction: ID={created_extra.id}, deduction_percentage={created_extra.deduction_percentage}, no_of_bags={created_extra.no_of_bags}")
                
                # Calculate and update total deductions
                deduction.calculate_total_deduction()
                deduction.save()
                
                # Update QA status to True when admin creates deduction
                weight_entry.qa_status = True
                weight_entry.save(update_fields=['qa_status'])
                logger.info(f"Updated QA status to True for weight entry: {weight_entry.weight_entry_id}")
                
                # Return created deduction details with admin view
                response_serializer = AllDeductionsSerializer(deduction)
                return Response({
                    "message": "Deduction created successfully by admin",
                    "deduction": response_serializer.data
                }, status=status.HTTP_201_CREATED)
            else:
                logger.error(f"AdminCreateDeductionSerializer validation failed: {serializer.errors}")
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                
        except WeightBridgeEntry.DoesNotExist:
            return Response(
                {"detail": "Weight bridge entry not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {"detail": f"Error creating deduction: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'])
    def operator_create(self, request):
        """Create deduction by weight bridge entry ID - operator endpoint."""
        try:
            serializer = OperatorCreateDeductionSerializer(data=request.data)
            
            if serializer.is_valid():
                # Get the weight bridge entry
                weight_entry = WeightBridgeEntry.objects.get(
                    weight_entry_id=serializer.validated_data['weight_entry_id']
                )
                
                # Create the main deduction with default values
                deduction_data = {
                    'weight_entry': weight_entry,
                    'hecto_litre_weight': None  # Default to None
                }
                
                deduction = WeightBridgeDeduction.objects.create(**deduction_data)
                
                # Create protein deductions
                if 'protein_deductions' in serializer.validated_data:
                    for protein_data in serializer.validated_data['protein_deductions']:
                        protein_data['deduction'] = deduction
                        # Set default deduction_amount if not provided
                        if 'deduction_amount' not in protein_data:
                            protein_data['deduction_amount'] = Decimal('0.00')
                        ProteinDeduction.objects.create(**protein_data)
                
                # Create moisture deductions
                if 'moisture_deductions' in serializer.validated_data:
                    for moisture_data in serializer.validated_data['moisture_deductions']:
                        moisture_data['deduction'] = deduction
                        # Set default deduction_amount if not provided
                        if 'deduction_amount' not in moisture_data:
                            moisture_data['deduction_amount'] = Decimal('0.00')
                        MoistureDeduction.objects.create(**moisture_data)
                
                # Create bardana deductions
                if 'bardana_deductions' in serializer.validated_data:
                    for bardana_data in serializer.validated_data['bardana_deductions']:
                        bardana_data['deduction'] = deduction
                        BardanaDeduction.objects.create(**bardana_data)
                
                # Create extra deductions
                if 'extra_deductions' in serializer.validated_data:
                    for extra_data in serializer.validated_data['extra_deductions']:
                        extra_data['deduction'] = deduction
                        # Set default deduction_amount if not provided
                        if 'deduction_amount' not in extra_data:
                            extra_data['deduction_amount'] = Decimal('0.00')
                        ExtraDeduction.objects.create(**extra_data)
                
                # Return created deduction details
                response_serializer = OperatorDeductionSerializer(deduction)
                return Response({
                    "message": "Deduction created successfully",
                    "deduction": response_serializer.data
                }, status=status.HTTP_201_CREATED)
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                
        except WeightBridgeEntry.DoesNotExist:
            return Response(
                {"detail": "Weight bridge entry not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {"detail": f"Error creating deduction: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get deduction summary statistics."""
        # Get date range from query params
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        queryset = self.get_queryset()
        
        if start_date:
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__gte=start_date)
            except ValueError:
                return Response(
                    {"error": "Invalid start_date format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        if end_date:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__lte=end_date)
            except ValueError:
                return Response(
                    {"error": "Invalid end_date format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Calculate summary statistics
        summary = queryset.aggregate(
            total_entries=Count('deduction_id'),
            total_deduction_amount=Sum('total_deduction_amount'),
            total_dalali_amount=Sum('dalali_amount'),
            total_labour_amount=Sum('labour_amount'),
            total_tds_amount=Sum('tds_amount'),
            total_cd1_amount=Sum('cd1_percentage_amount')
        )
        
        return Response(summary)
    
    @action(detail=False, methods=['get'])
    def by_supplier(self, request):
        """Get deductions grouped by supplier."""
        supplier_id = request.query_params.get('supplier_id')
        
        if supplier_id:
            queryset = self.get_queryset().filter(weight_entry__supplier_id=supplier_id)
        else:
            queryset = self.get_queryset()
        
        # Group by supplier
        supplier_summary = queryset.values(
            'weight_entry__supplier__name',
            'weight_entry__supplier__supplier_id'
        ).annotate(
            total_entries=Count('deduction_id'),
            total_deduction_amount=Sum('total_deduction_amount'),
            total_dalali_amount=Sum('dalali_amount'),
            total_labour_amount=Sum('labour_amount')
        ).order_by('-total_deduction_amount')
        
        return Response(supplier_summary)
    
    @action(detail=False, methods=['get'])
    def by_op_inop(self, request):
        """Get deductions grouped by OP/INOP status."""
        op_inop = request.query_params.get('op_inop')
        
        if op_inop:
            queryset = self.get_queryset().filter(op_inop=op_inop)
        else:
            queryset = self.get_queryset()
        
        # Group by op_inop
        op_inop_summary = queryset.values('op_inop').annotate(
            total_entries=Count('deduction_id'),
            total_deduction_amount=Sum('total_deduction_amount'),
            total_dalali_amount=Sum('dalali_amount'),
            total_labour_amount=Sum('labour_amount'),
            total_tds_amount=Sum('tds_amount'),
            total_cd1_amount=Sum('cd1_percentage_amount')
        ).order_by('op_inop')
        
        return Response(op_inop_summary)
    
    @action(detail=False, methods=['get'])
    def by_date_range(self, request):
        """Get deductions for a specific date range."""
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        if not start_date or not end_date:
            return Response(
                {"error": "Both start_date and end_date are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {"error": "Invalid date format. Use YYYY-MM-DD"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        queryset = self.get_queryset().filter(
            created_at__date__range=[start_date, end_date]
        )
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def recalculate(self, request, pk=None):
        """Recalculate deductions for a specific entry."""
        deduction = self.get_object()
        deduction.calculate_total_deduction()
        deduction.save()
        
        serializer = self.get_serializer(deduction)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def bulk_recalculate(self, request):
        """Recalculate deductions for multiple entries."""
        deduction_ids = request.data.get('deduction_ids', [])
        
        if not deduction_ids:
            return Response(
                {"error": "deduction_ids is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        updated_count = 0
        for deduction_id in deduction_ids:
            try:
                deduction = WeightBridgeDeduction.objects.get(deduction_id=deduction_id)
                deduction.calculate_total_deduction()
                deduction.save()
                updated_count += 1
            except WeightBridgeDeduction.DoesNotExist:
                continue
        
        return Response({
            "message": f"Successfully recalculated {updated_count} deductions",
            "updated_count": updated_count
        })
    



    
    @action(detail=True, methods=['patch'])
    def admin_update(self, request, pk=None):
        """Admin endpoint to update deduction percentages and operational fields."""
        from django.db import transaction
        
        # Check if user is admin
        if not hasattr(request.user, 'role') or request.user.role != 'ADMIN':
            return Response(
                {"detail": "Only admin users can update deduction percentages"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            deduction = self.get_object()
            
            with transaction.atomic():
                # Update main deduction fields
                from decimal import Decimal
                for field in ['op_inop', 'hecto_litre_weight', 'variation', 
                              'variation_deduction_amount', 'tds_amount', 'cd1_percentage_amount']:
                    if field in request.data:
                        value = request.data[field]
                        # Convert numeric values to Decimal
                        if field != 'op_inop' and value is not None:
                            value = Decimal(str(value))
                        setattr(deduction, field, value)
                
                # Update protein deductions percentages
                if 'protein_deductions' in request.data:
                    for protein_data in request.data['protein_deductions']:
                        try:
                            protein_deduction = ProteinDeduction.objects.get(
                                id=protein_data['id'],
                                deduction=deduction
                            )
                            protein_deduction.deduction_percentage = Decimal(str(protein_data['deduction_percentage']))
                            # Update no_of_bags if provided and user is admin
                            if 'no_of_bags' in protein_data and request.user.role == 'ADMIN':
                                protein_deduction.no_of_bags = int(protein_data['no_of_bags'])
                            protein_deduction.save()
                        except (ProteinDeduction.DoesNotExist, KeyError):
                            continue
                
                # Update moisture deductions percentages
                if 'moisture_deductions' in request.data:
                    for moisture_data in request.data['moisture_deductions']:
                        try:
                            moisture_deduction = MoistureDeduction.objects.get(
                                id=moisture_data['id'],
                                deduction=deduction
                            )
                            moisture_deduction.deduction_percentage = Decimal(str(moisture_data['deduction_percentage']))
                            # Update no_of_bags if provided and user is admin
                            if 'no_of_bags' in moisture_data and request.user.role == 'ADMIN':
                                moisture_deduction.no_of_bags = int(moisture_data['no_of_bags'])
                            moisture_deduction.save()
                        except (MoistureDeduction.DoesNotExist, KeyError):
                            continue
                
                # Update extra deductions percentages
                if 'extra_deductions' in request.data:
                    for extra_data in request.data['extra_deductions']:
                        try:
                            extra_deduction = ExtraDeduction.objects.get(
                                id=extra_data['id'],
                                deduction=deduction
                            )
                            extra_deduction.deduction_percentage = Decimal(str(extra_data['deduction_percentage']))
                            # Update no_of_bags if provided and user is admin
                            if 'no_of_bags' in extra_data and request.user.role == 'ADMIN':
                                extra_deduction.no_of_bags = int(extra_data['no_of_bags'])
                            extra_deduction.save()
                        except (ExtraDeduction.DoesNotExist, KeyError):
                            continue
                
                # Recalculate total deduction after updating percentages
                deduction.calculate_total_deduction()
                deduction.save()
            
            # Return updated deduction details
            response_serializer = WeightBridgeDeductionSerializer(deduction)
            return Response({
                "message": "Deduction updated successfully",
                "deduction": response_serializer.data
            })
                
        except WeightBridgeDeduction.DoesNotExist:
            return Response(
                {"detail": "Deduction not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {"detail": f"Error updating deduction: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def all_deductions(self, request):
        """Admin endpoint to view all deduction data with comprehensive details."""
        # Optional: Add admin check if needed
        # if not hasattr(request.user, 'role') or request.user.role != 'ADMIN':
        #     return Response(
        #         {"detail": "Only admin users can view all deduction data"},
        #         status=status.HTTP_403_FORBIDDEN
        #     )
        
        queryset = self.get_queryset().select_related('weight_entry__supplier').prefetch_related(
            'protein_deductions', 'moisture_deductions', 'bardana_deductions', 'extra_deductions'
        )
        
        # Apply filters from query params
        vehicle_no = request.query_params.get('vehicle_no')
        if vehicle_no:
            queryset = queryset.filter(weight_entry__vehicle_no__icontains=vehicle_no)
        
        supplier_id = request.query_params.get('supplier_id')
        if supplier_id:
            queryset = queryset.filter(weight_entry__supplier_id=supplier_id)
        
        date_from = request.query_params.get('date_from')
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__gte=date_from)
            except ValueError:
                return Response(
                    {"error": "Invalid date_from format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        date_to = request.query_params.get('date_to')
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__lte=date_to)
            except ValueError:
                return Response(
                    {"error": "Invalid date_to format. Use YYYY-MM-DD"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        op_inop = request.query_params.get('op_inop')
        if op_inop:
            queryset = queryset.filter(op_inop=op_inop)
        
        # Paginate results
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = AllDeductionsSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = AllDeductionsSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def recalculate_po_statuses(self, request):
        """Recalculate statuses for all purchase orders based on current delivered weights."""
        try:
            # Get all purchase orders that have weight bridge entries
            pos_with_entries = PurchaseOrder.objects.filter(
                po_no__in=WeightBridgeEntry.objects.values_list('po_no', flat=True).distinct()
            ).exclude(po_no__isnull=True)
            
            updated_count = 0
            for po in pos_with_entries:
                old_status = po.status
                new_status = calculate_po_status(po.po_no)
                
                if old_status != new_status:
                    po.status = new_status
                    po.save(update_fields=['status'])
                    updated_count += 1
                    logger.info(f"Updated PO {po.po_no} status from {old_status} to {new_status}")
            
            return Response({
                "message": f"Successfully recalculated statuses for {updated_count} purchase orders",
                "updated_count": updated_count,
                "total_processed": len(pos_with_entries)
            })
            
        except Exception as e:
            logger.error(f"Error recalculating statuses: {str(e)}")
            return Response(
                {"error": f"Failed to recalculate statuses: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def po_status_summary(self, request):
        """Get summary of statuses for purchase orders."""
        try:
            # Get status statistics
            status_stats = PurchaseOrder.objects.values('status').annotate(
                count=Count('po_id')
            ).order_by('status')
            
            # Get recent deliveries
            recent_deliveries = WeightBridgeEntry.objects.filter(
                truckout=True,
                po_no__isnull=False
            ).select_related('supplier').order_by('-updated_at')[:10]
            
            recent_data = []
            for entry in recent_deliveries:
                po_status = calculate_po_status(entry.po_no) if entry.po_no else None
                recent_data.append({
                    'po_no': entry.po_no,
                    'vehicle_no': entry.vehicle_no,
                    'supplier': entry.supplier.name,
                    'bill_weight': float(entry.bill_weight),
                    'status': po_status,
                    'truckout_time': entry.updated_at.isoformat()
                })
            
            return Response({
                "status_statistics": list(status_stats),
                "recent_deliveries": recent_data
            })
            
        except Exception as e:
            logger.error(f"Error getting PO status summary: {str(e)}")
            return Response(
                {"error": f"Failed to get PO status summary: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ProteinDeductionViewSet(viewsets.ModelViewSet):
    """ViewSet for protein deductions."""
    
    queryset = ProteinDeduction.objects.all()
    serializer_class = ProteinDeductionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['deduction', 'stack_no']
    search_fields = ['remark']
    ordering_fields = ['created_at', 'protein_percentage', 'deduction_percentage']
    ordering = ['-created_at']


class MoistureDeductionViewSet(viewsets.ModelViewSet):
    """ViewSet for moisture deductions."""
    
    queryset = MoistureDeduction.objects.all()
    serializer_class = MoistureDeductionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['deduction', 'stack_no']
    search_fields = ['remark']
    ordering_fields = ['created_at', 'moisture_percentage', 'deduction_percentage']
    ordering = ['-created_at']


class BardanaDeductionViewSet(viewsets.ModelViewSet):
    """ViewSet for bardana deductions."""
    
    queryset = BardanaDeduction.objects.all()
    serializer_class = BardanaDeductionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['deduction', 'bag_type', 'quality']
    search_fields = ['remark']
    ordering_fields = ['created_at', 'number_of_bags', 'deduction_amount']
    ordering = ['-created_at']


class ExtraDeductionViewSet(viewsets.ModelViewSet):
    """ViewSet for extra deductions."""
    
    queryset = ExtraDeduction.objects.all()
    serializer_class = ExtraDeductionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['deduction']
    search_fields = ['remark']
    ordering_fields = ['created_at', 'deduction_percentage']
    ordering = ['-created_at']


class AdminProteinDeductionViewSet(viewsets.ModelViewSet):
    """Admin ViewSet for protein deductions - allows updating no_of_bags field."""
    
    queryset = ProteinDeduction.objects.all()
    serializer_class = AdminProteinDeductionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['deduction', 'stack_no']
    search_fields = ['remark']
    ordering_fields = ['created_at', 'protein_percentage', 'deduction_percentage']
    ordering = ['-created_at']
    
    def update(self, request, *args, **kwargs):
        """Override update to only allow admins to modify no_of_bags."""
        # Check if user is admin
        if request.user.role != 'ADMIN':
            return Response(
                {"error": "Only admins can update the no_of_bags field"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return super().update(request, *args, **kwargs)
    
    def partial_update(self, request, *args, **kwargs):
        """Override partial_update to only allow admins to modify no_of_bags."""
        # Check if user is admin
        if request.user.role != 'ADMIN':
            return Response(
                {"error": "Only admins can update the no_of_bags field"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return super().partial_update(request, *args, **kwargs)


class AdminMoistureDeductionViewSet(viewsets.ModelViewSet):
    """Admin ViewSet for moisture deductions - allows updating no_of_bags field."""
    
    queryset = MoistureDeduction.objects.all()
    serializer_class = AdminMoistureDeductionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['deduction', 'stack_no']
    search_fields = ['remark']
    ordering_fields = ['created_at', 'moisture_percentage', 'deduction_percentage']
    ordering = ['-created_at']
    
    def update(self, request, *args, **kwargs):
        """Override update to only allow admins to modify no_of_bags."""
        # Check if user is admin
        if request.user.role != 'ADMIN':
            return Response(
                {"error": "Only admins can update the no_of_bags field"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return super().update(request, *args, **kwargs)
    
    def partial_update(self, request, *args, **kwargs):
        """Override partial_update to only allow admins to modify no_of_bags."""
        # Check if user is admin
        if request.user.role != 'ADMIN':
            return Response(
                {"error": "Only admins can update the no_of_bags field"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return super().partial_update(request, *args, **kwargs)


class AdminExtraDeductionViewSet(viewsets.ModelViewSet):
    """Admin ViewSet for extra deductions - allows updating no_of_bags field."""
    
    queryset = ExtraDeduction.objects.all()
    serializer_class = AdminExtraDeductionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['deduction']
    search_fields = ['remark']
    ordering_fields = ['created_at', 'deduction_percentage']
    ordering = ['-created_at']
    
    def update(self, request, *args, **kwargs):
        """Override update to only allow admins to modify no_of_bags."""
        # Check if user is admin
        if request.user.role != 'ADMIN':
            return Response(
                {"error": "Only admins can update the no_of_bags field"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return super().update(request, *args, **kwargs)
    
    def partial_update(self, request, *args, **kwargs):
        """Override partial_update to only allow admins to modify no_of_bags."""
        # Check if user is admin
        if request.user.role != 'ADMIN':
            return Response(
                {"error": "Only admins can update the no_of_bags field"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return super().partial_update(request, *args, **kwargs) 