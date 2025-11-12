from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import datetime
import logging

from .models import FinishedGoodsEntry
from .serializers import (
    FinishedGoodsEntrySerializer,
    FinishedGoodsEntryCreateSerializer,
    FinishedGoodsEntryUpdateSerializer,
    MarkLoadedSerializer,
    FinishedGoodsTruckOutCreateSerializer,
    BillImageUploadSerializer,
    CompleteTruckOutSerializer
)
from apps.core.storage import image_storage_service

logger = logging.getLogger(__name__)


class FinishedGoodsEntryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing finished goods entries.
    
    Provides:
    - List finished goods entries with pagination, search, and filtering
    - Create new finished goods entry (empty truck arrival)
    - Retrieve entry details
    - Update entry
    - Delete entry
    - Mark entry as loaded (when truck departs with load)
    """
    
    queryset = FinishedGoodsEntry.objects.all()
    serializer_class = FinishedGoodsEntrySerializer
    permission_classes = [IsAuthenticated]
    
    # Enable filtering, searching, and ordering
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['vehicle_no', 'is_loaded', 'entry_time', 'party']
    search_fields = ['vehicle_no', 'party__particulars']
    ordering_fields = ['entry_time', 'created_at', 'updated_at', 'net_weight', 'variance']
    ordering = ['-entry_time']  # Default: newest first
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return FinishedGoodsEntryCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return FinishedGoodsEntryUpdateSerializer
        elif self.action == 'mark_loaded':
            return MarkLoadedSerializer
        elif self.action == 'create_truck_out':
            return FinishedGoodsTruckOutCreateSerializer
        elif self.action == 'upload_bill_image':
            return BillImageUploadSerializer
        elif self.action == 'complete_truck_out':
            return CompleteTruckOutSerializer
        return FinishedGoodsEntrySerializer
    
    def get_queryset(self):
        """Override to filter entries based on query parameters."""
        queryset = FinishedGoodsEntry.objects.all()
        
        # Filter by is_loaded status if provided
        is_loaded = self.request.query_params.get('is_loaded', None)
        if is_loaded is not None:
            is_loaded_bool = is_loaded.lower() == 'true'
            queryset = queryset.filter(is_loaded=is_loaded_bool)
        
        # Handle date range queries
        entry_time_gte = self.request.query_params.get('entry_time__gte', None)
        if entry_time_gte:
            try:
                # Parse ISO datetime string and make it timezone-aware
                if 'T' in entry_time_gte:
                    dt = datetime.fromisoformat(entry_time_gte.replace('Z', '+00:00'))
                    if timezone.is_naive(dt):
                        dt = timezone.make_aware(dt, timezone.get_current_timezone())
                    queryset = queryset.filter(entry_time__gte=dt)
                else:
                    # If just date, use date filter
                    queryset = queryset.filter(entry_time__date__gte=entry_time_gte)
            except (ValueError, AttributeError):
                # If parsing fails, try direct filter (Django might handle it)
                queryset = queryset.filter(entry_time__gte=entry_time_gte)
        
        entry_time_lte = self.request.query_params.get('entry_time__lte', None)
        if entry_time_lte:
            try:
                # Parse ISO datetime string and make it timezone-aware
                if 'T' in entry_time_lte:
                    dt = datetime.fromisoformat(entry_time_lte.replace('Z', '+00:00'))
                    if timezone.is_naive(dt):
                        dt = timezone.make_aware(dt, timezone.get_current_timezone())
                    queryset = queryset.filter(entry_time__lte=dt)
                else:
                    # If just date, use date filter
                    queryset = queryset.filter(entry_time__date__lte=entry_time_lte)
            except (ValueError, AttributeError):
                # If parsing fails, try direct filter (Django might handle it)
                queryset = queryset.filter(entry_time__lte=entry_time_lte)
        
        return queryset
    
    def create(self, request, *args, **kwargs):
        """Create a new finished goods entry (empty truck arrival)."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry = serializer.save()
        
        # Return full entry data
        response_serializer = FinishedGoodsEntrySerializer(entry)
        return Response(
            {
                'success': True,
                'message': 'Finished goods entry created successfully',
                'data': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )
    
    def list(self, request, *args, **kwargs):
        """List finished goods entries."""
        response = super().list(request, *args, **kwargs)
        
        return Response({
            'success': True,
            'data': response.data
        })
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve finished goods entry details."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def update(self, request, *args, **kwargs):
        """Update finished goods entry."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        # Prevent updating if already loaded
        if instance.is_loaded:
            return Response(
                {
                    'success': False,
                    'message': 'Cannot update entry that is already marked as loaded'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        entry = serializer.save()
        
        # Return full entry data
        response_serializer = FinishedGoodsEntrySerializer(entry)
        return Response({
            'success': True,
            'message': 'Finished goods entry updated successfully',
            'data': response_serializer.data
        })
    
    def destroy(self, request, *args, **kwargs):
        """Delete finished goods entry."""
        instance = self.get_object()
        vehicle_no = instance.vehicle_no
        
        # Prevent deletion if already loaded
        if instance.is_loaded:
            return Response(
                {
                    'success': False,
                    'message': 'Cannot delete entry that is already marked as loaded'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        instance.delete()
        
        return Response({
            'success': True,
            'message': f'Finished goods entry for vehicle {vehicle_no} deleted successfully'
        }, status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=True, methods=['post'], url_path='mark-loaded')
    def mark_loaded(self, request, pk=None):
        """
        Mark a finished goods entry as loaded.
        This is called when the truck departs with the finished goods.
        
        Requires:
        - loaded_weight: Weight of truck when it leaves with load
        """
        entry = self.get_object()
        
        # Check if already loaded
        if entry.is_loaded:
            return Response(
                {
                    'success': False,
                    'message': 'Entry is already marked as loaded'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate loaded weight
        serializer = MarkLoadedSerializer(
            data=request.data,
            context={'instance': entry}
        )
        serializer.is_valid(raise_exception=True)
        
        # Update entry
        entry.loaded_weight = serializer.validated_data['loaded_weight']
        entry.is_loaded = True
        entry.departure_time = timezone.now()
        entry.save()
        
        # Return updated entry
        response_serializer = FinishedGoodsEntrySerializer(entry)
        return Response({
            'success': True,
            'message': f'Vehicle {entry.vehicle_no} marked as loaded and departed',
            'data': response_serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='pending')
    def pending_entries(self, request):
        """Get all pending entries (not yet loaded)."""
        pending_entries = self.get_queryset().filter(is_loaded=False)
        
        # Apply pagination
        page = self.paginate_queryset(pending_entries)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(pending_entries, many=True)
        return Response({
            'success': True,
            'data': serializer.data,
            'count': pending_entries.count()
        })
    
    @action(detail=False, methods=['get'], url_path='loaded')
    def loaded_entries(self, request):
        """Get all loaded entries (trucks that have departed)."""
        loaded_entries = self.get_queryset().filter(is_loaded=True)
        
        # Apply pagination
        page = self.paginate_queryset(loaded_entries)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(loaded_entries, many=True)
        return Response({
            'success': True,
            'data': serializer.data,
            'count': loaded_entries.count()
        })
    
    @action(detail=False, methods=['post'], url_path='create-truck-out')
    def create_truck_out(self, request):
        """
        Create a detailed truck out record (updates existing entry with shipping details).
        This is an alternative to the simple mark_loaded workflow.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Create truck out record (updates entry with details)
        entry = serializer.save()
        
        # Return full entry data
        response_serializer = FinishedGoodsEntrySerializer(entry)
        return Response(
            {
                'success': True,
                'message': 'Finished goods truck out created successfully',
                'data': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'], url_path='upload-bill-image')
    def upload_bill_image(self, request, pk=None):
        """
        Upload bill image for an entry.
        Image will be saved to S3 or local storage based on configuration.
        """
        entry = self.get_object()
        
        # Validate image upload
        serializer = BillImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        bill_image = serializer.validated_data['bill_image']
        
        try:
            # Generate unique filename using entry_id
            entry_id_str = str(entry.entry_id)
            
            # Determine file extension
            file_extension = '.' + bill_image.name.split('.')[-1].lower() if '.' in bill_image.name else '.jpg'
            
            # Use a custom doc_type for finished goods bills
            doc_type = 'bill'
            
            # Save image using storage service
            save_result = image_storage_service.save_image(
                entry_id_str,
                doc_type,
                bill_image
            )
            
            if not save_result['success']:
                return Response(
                    {
                        'success': False,
                        'error': f"Failed to save bill image: {save_result.get('error', 'Unknown error')}"
                    },
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            # Update entry with image path and storage type
            entry.bill_image_path = save_result['file_path']
            entry.bill_image_storage_type = save_result['storage_type']
            entry.save()
            
            # Return updated entry data
            response_serializer = FinishedGoodsEntrySerializer(entry)
            return Response({
                'success': True,
                'message': 'Bill image uploaded successfully',
                'data': response_serializer.data,
                'image_info': {
                    'file_path': save_result['file_path'],
                    'filename': save_result['filename'],
                    'storage_type': save_result['storage_type']
                }
            })
            
        except Exception as e:
            logger.error(f"Error uploading bill image for entry {entry.entry_id}: {str(e)}")
            return Response(
                {
                    'success': False,
                    'error': f'Failed to upload bill image: {str(e)}'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'], url_path='complete-truck-out')
    def complete_truck_out(self, request):
        """
        Complete truck out with all details and bill image in one request.
        This endpoint handles:
        1. Validating all truck out data
        2. Uploading bill image
        3. Updating entry with all details
        4. Marking as loaded and departed
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        entry_id = serializer.validated_data['entry_id']
        bill_image = serializer.validated_data['bill_image']
        bilti_image = serializer.validated_data.get('bilti_image')
        
        try:
            # Get the entry
            entry = FinishedGoodsEntry.objects.get(entry_id=entry_id)
            
            # Save bill image first
            entry_id_str = str(entry_id)
            doc_type = 'bill'
            
            save_result = image_storage_service.save_image(
                entry_id_str,
                doc_type,
                bill_image
            )
            
            if not save_result['success']:
                return Response(
                    {
                        'success': False,
                        'error': f"Failed to save bill image: {save_result.get('error', 'Unknown error')}"
                    },
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            # Save bilti image if provided
            bilti_save_result = None
            if bilti_image:
                bilti_doc_type = 'bilti'
                bilti_save_result = image_storage_service.save_image(
                    entry_id_str,
                    bilti_doc_type,
                    bilti_image
                )
                
                if not bilti_save_result['success']:
                    return Response(
                        {
                            'success': False,
                            'error': f"Failed to save bilti image: {bilti_save_result.get('error', 'Unknown error')}"
                        },
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR
                    )
            
            # Update entry with all details
            entry.loaded_weight = serializer.validated_data['loaded_weight']
            entry.party_id = serializer.validated_data['party']
            entry.bill_weight = serializer.validated_data['bill_weight']
            entry.bag_50kg_count = serializer.validated_data['bag_50kg_count']
            entry.bag_30kg_count = serializer.validated_data['bag_30kg_count']
            entry.bag_20kg_count = serializer.validated_data['bag_20kg_count']
            entry.bill_image_path = save_result['file_path']
            entry.bill_image_storage_type = save_result['storage_type']
            
            # Update bilti image fields if bilti image was uploaded
            if bilti_save_result:
                entry.bilti_image_path = bilti_save_result['file_path']
                entry.bilti_image_storage_type = bilti_save_result['storage_type']
            
            entry.is_loaded = True
            entry.departure_time = timezone.now()
            entry.save()
            
            # Return updated entry data
            response_serializer = FinishedGoodsEntrySerializer(entry)
            return Response({
                'success': True,
                'message': f'Truck {entry.vehicle_no} successfully marked as out',
                'data': response_serializer.data
            }, status=status.HTTP_200_OK)
            
        except FinishedGoodsEntry.DoesNotExist:
            return Response(
                {
                    'success': False,
                    'error': f'Entry with ID {entry_id} not found'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error completing truck out for entry {entry_id}: {str(e)}")
            return Response(
                {
                    'success': False,
                    'error': f'Failed to complete truck out: {str(e)}'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'], url_path='bill-image')
    def get_bill_image(self, request, pk=None):
        """
        Get bill image URL or download link for an entry.
        """
        entry = self.get_object()
        
        if not entry.bill_image_path:
            return Response(
                {
                    'success': False,
                    'error': 'No bill image uploaded for this entry'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        # If S3 storage, generate presigned URL
        if entry.bill_image_storage_type == 's3':
            try:
                from apps.core.storage import image_storage_service
                import boto3
                from botocore.exceptions import ClientError
                from django.conf import settings
                
                # Generate presigned URL (valid for 1 hour)
                s3_client = boto3.client(
                    's3',
                    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                    region_name=settings.AWS_S3_REGION_NAME
                )
                
                presigned_url = s3_client.generate_presigned_url(
                    'get_object',
                    Params={
                        'Bucket': settings.AWS_STORAGE_BUCKET_NAME,
                        'Key': entry.bill_image_path
                    },
                    ExpiresIn=3600  # 1 hour
                )
                
                return Response({
                    'success': True,
                    'download_url': presigned_url,
                    'filename': entry.bill_image_path.split('/')[-1],
                    'storage_type': 's3'
                })
                
            except Exception as e:
                logger.error(f"Error generating presigned URL: {str(e)}")
                return Response(
                    {
                        'success': False,
                        'error': f'Failed to generate download URL: {str(e)}'
                    },
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        else:
            # Local storage - return file path
            from django.conf import settings
            from django.http import FileResponse
            import os
            from pathlib import Path
            
            # The bill_image_path from storage service is already a full path for local storage
            # Check if it's an absolute path or relative to MEDIA_ROOT
            if os.path.isabs(entry.bill_image_path):
                file_path = entry.bill_image_path
            else:
                file_path = os.path.join(settings.MEDIA_ROOT, entry.bill_image_path)
            
            if os.path.exists(file_path):
                # Determine content type from file extension
                file_ext = Path(file_path).suffix.lower()
                content_types = {
                    '.jpg': 'image/jpeg',
                    '.jpeg': 'image/jpeg',
                    '.png': 'image/png',
                    '.pdf': 'application/pdf'
                }
                content_type = content_types.get(file_ext, 'image/jpeg')
                
                return FileResponse(
                    open(file_path, 'rb'),
                    content_type=content_type
                )
            else:
                return Response(
                    {
                        'success': False,
                        'error': 'Bill image file not found'
                    },
                    status=status.HTTP_404_NOT_FOUND
                )
    
    @action(detail=True, methods=['get'], url_path='download-pdf')
    def download_pdf(self, request, pk=None):
        """
        Generate and download a PDF containing bill and bilti images for a finished goods entry.
        """
        from django.http import FileResponse
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.utils import ImageReader
        from PIL import Image
        import tempfile
        import os
        from pathlib import Path
        from django.conf import settings
        import io
        
        try:
            entry = self.get_object()
            entry_id = str(entry.entry_id)
            
            # Check if entry has bill image
            if not entry.bill_image_path:
                return Response(
                    {
                        'success': False,
                        'error': 'No bill image found for this entry'
                    },
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Create a temporary PDF file
            pdf_buffer = io.BytesIO()
            c = canvas.Canvas(pdf_buffer, pagesize=A4)
            width, height = A4
            
            # Add title page
            c.setFont("Helvetica-Bold", 18)
            c.drawString(50, height - 80, "Finished Goods Truck Out")
            c.setFont("Helvetica", 12)
            c.drawString(50, height - 110, f"Entry ID: {entry_id}")
            c.drawString(50, height - 130, f"Vehicle No: {entry.vehicle_no}")
            party_name = entry.party.particulars if entry.party else 'N/A'
            c.drawString(50, height - 150, f"Party: {party_name}")
            c.drawString(50, height - 170, f"Bill Weight: {entry.bill_weight or 'N/A'} kg")
            c.drawString(50, height - 190, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Helper function to get image from S3 or local
            def get_image_data(image_path, storage_type):
                if storage_type == 's3':
                    try:
                        import boto3
                        s3_client = boto3.client(
                            's3',
                            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                            region_name=settings.AWS_S3_REGION_NAME
                        )
                        response = s3_client.get_object(
                            Bucket=settings.AWS_STORAGE_BUCKET_NAME,
                            Key=image_path
                        )
                        return io.BytesIO(response['Body'].read())
                    except Exception as e:
                        logger.error(f"Error fetching image from S3: {str(e)}")
                        return None
                else:
                    # Local storage
                    if os.path.isabs(image_path):
                        file_path = image_path
                    else:
                        file_path = os.path.join(settings.MEDIA_ROOT, image_path)
                    
                    if os.path.exists(file_path):
                        return file_path
                    return None
            
            # Add bill image
            c.showPage()  # New page for bill image
            c.setFont("Helvetica-Bold", 16)
            c.drawString(50, height - 50, "Bill Image")
            
            bill_image_data = get_image_data(entry.bill_image_path, entry.bill_image_storage_type)
            if bill_image_data:
                try:
                    img = Image.open(bill_image_data)
                    img_width, img_height = img.size
                    
                    # Calculate scaling to fit page (with margins)
                    max_width = width - 100
                    max_height = height - 150
                    scale = min(max_width / img_width, max_height / img_height)
                    
                    new_width = img_width * scale
                    new_height = img_height * scale
                    
                    # Center the image
                    x = (width - new_width) / 2
                    y = height - 100 - new_height
                    
                    img_reader = ImageReader(img)
                    c.drawImage(img_reader, x, y, width=new_width, height=new_height)
                except Exception as e:
                    logger.error(f"Error adding bill image to PDF: {str(e)}")
                    c.drawString(50, height - 100, f"Error loading bill image: {str(e)}")
            else:
                c.drawString(50, height - 100, "Bill image not found")
            
            # Add bilti image if available
            if entry.bilti_image_path:
                c.showPage()  # New page for bilti image
                c.setFont("Helvetica-Bold", 16)
                c.drawString(50, height - 50, "Bilti Image")
                
                bilti_image_data = get_image_data(entry.bilti_image_path, entry.bilti_image_storage_type)
                if bilti_image_data:
                    try:
                        img = Image.open(bilti_image_data)
                        img_width, img_height = img.size
                        
                        # Calculate scaling to fit page (with margins)
                        max_width = width - 100
                        max_height = height - 150
                        scale = min(max_width / img_width, max_height / img_height)
                        
                        new_width = img_width * scale
                        new_height = img_height * scale
                        
                        # Center the image
                        x = (width - new_width) / 2
                        y = height - 100 - new_height
                        
                        img_reader = ImageReader(img)
                        c.drawImage(img_reader, x, y, width=new_width, height=new_height)
                    except Exception as e:
                        logger.error(f"Error adding bilti image to PDF: {str(e)}")
                        c.drawString(50, height - 100, f"Error loading bilti image: {str(e)}")
                else:
                    c.drawString(50, height - 100, "Bilti image not found")
            
            # Save PDF
            c.save()
            
            # Get PDF data
            pdf_buffer.seek(0)
            
            # Check if using S3 - return presigned URL
            if image_storage_service.use_s3:
                try:
                    # Upload PDF to S3
                    pdf_key = f"finished_goods_pdfs/{entry_id}.pdf"
                    image_storage_service.s3_client.put_object(
                        Bucket=image_storage_service.bucket_name,
                        Key=pdf_key,
                        Body=pdf_buffer.getvalue(),
                        ContentType='application/pdf'
                    )
                    
                    # Generate presigned URL
                    download_url = image_storage_service.s3_client.generate_presigned_url(
                        'get_object',
                        Params={'Bucket': image_storage_service.bucket_name, 'Key': pdf_key},
                        ExpiresIn=3600  # 1 hour
                    )
                    
                    return Response({
                        'success': True,
                        'download_url': download_url,
                        'filename': f"finished_goods_{entry_id}.pdf"
                    }, status=status.HTTP_200_OK)
                except Exception as e:
                    logger.error(f"Error uploading PDF to S3: {str(e)}")
                    return Response({
                        'success': False,
                        'error': f'Failed to generate download URL: {str(e)}'
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            else:
                # Local storage - return file directly
                response = FileResponse(pdf_buffer, content_type='application/pdf')
                response['Content-Disposition'] = f'attachment; filename="finished_goods_{entry_id}.pdf"'
                return response
            
        except FinishedGoodsEntry.DoesNotExist:
            return Response(
                {
                    'success': False,
                    'error': 'Entry not found'
                },
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error generating PDF for entry {pk}: {str(e)}")
            return Response(
                {
                    'success': False,
                    'error': f'Failed to generate PDF: {str(e)}'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def handle_exception(self, exc):
        """Custom exception handling."""
        response = super().handle_exception(exc)
        
        if response is not None:
            custom_response_data = {
                'success': False,
                'error': {
                    'message': 'An error occurred',
                    'details': response.data
                }
            }
            response.data = custom_response_data
        
        return response

