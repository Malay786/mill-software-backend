import os
import uuid
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from django.conf import settings
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.utils import ImageReader
from PIL import Image
import logging
from datetime import datetime
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

logger = logging.getLogger(__name__)

# Import OCRSession to check manual entry data
try:
    from apps.ocr_processing.models import OCRSession
except ImportError:
    logger.warning("Could not import OCRSession model")


class ImageStorageService:
    """
    Service for managing document images and PDF generation
    Supports both local storage (development) and S3 storage (production)
    """
    
    def __init__(self):
        self.use_s3 = getattr(settings, 'USE_S3_STORAGE', False)
        
        if self.use_s3:
            # S3 Configuration
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_S3_REGION_NAME
            )
            self.bucket_name = settings.AWS_STORAGE_BUCKET_NAME
            self.session_images_prefix = 'session_images/'
            self.entry_pdfs_prefix = 'entry_pdfs/'
        else:
            # Local storage configuration
            self.base_path = Path(settings.MEDIA_ROOT)
            self.session_images_path = self.base_path / 'session_images'
            self.entry_pdfs_path = self.base_path / 'entry_pdfs'
            
            # Create directories if they don't exist
            self.session_images_path.mkdir(parents=True, exist_ok=True)
            self.entry_pdfs_path.mkdir(parents=True, exist_ok=True)
    
    def save_image(self, session_id: str, doc_type: str, image_file) -> Dict[str, any]:
        """
        Save uploaded image to storage (local or S3)
        
        Args:
            session_id: OCR session ID
            doc_type: Document type (bill, 9r, gatepass, anugya, truck)
            image_file: Uploaded file object
            
        Returns:
            Dict with success status and file path
        """
        try:
            # Validate document type
            valid_types = ['bill', '9r', 'gatepass', 'anugya', 'truck', 'bilti']
            if doc_type not in valid_types:
                return {
                    'success': False,
                    'error': f'Invalid document type. Must be one of: {valid_types}'
                }
            
            # Generate filename: {session_id}_{doc_type}.{extension}
            file_extension = Path(image_file.name).suffix.lower()
            if file_extension not in ['.jpg', '.jpeg', '.png', '.pdf']:
                return {
                    'success': False,
                    'error': 'Invalid file format. Only JPG, PNG, and PDF are supported.'
                }
            
            filename = f"{session_id}_{doc_type}{file_extension}"
            
            # Read file content once to avoid BytesIO issues
            file_content = b''
            for chunk in image_file.chunks():
                file_content += chunk
            
            if self.use_s3:
                # Save to S3
                s3_key = f"{self.session_images_prefix}{filename}"
                
                try:
                    # Upload to S3
                    self.s3_client.put_object(
                        Bucket=self.bucket_name,
                        Key=s3_key,
                        Body=file_content,
                        ContentType=self._get_content_type(file_extension)
                    )
                    
                    logger.info(f"Image saved to S3: {s3_key}")
                    
                    return {
                        'success': True,
                        'file_path': s3_key,
                        'filename': filename,
                        'doc_type': doc_type,
                        'storage_type': 's3'
                    }
                    
                except ClientError as e:
                    error_code = e.response['Error']['Code']
                    error_message = e.response['Error']['Message']
                    logger.error(f"S3 upload failed - Code: {error_code}, Message: {error_message}")
                    return {
                        'success': False,
                        'error': f'S3 upload failed: {error_code} - {error_message}'
                    }
                except NoCredentialsError:
                    logger.error("AWS credentials not found")
                    return {
                        'success': False,
                        'error': 'AWS credentials not configured'
                    }
                except Exception as e:
                    logger.error(f"Unexpected S3 error: {str(e)}")
                    return {
                        'success': False,
                        'error': f'S3 upload failed: {str(e)}'
                    }
            else:
                # Save to local storage
                file_path = self.session_images_path / filename
                
                with open(file_path, 'wb') as f:
                    f.write(file_content)
                
                logger.info(f"Image saved locally: {file_path}")
                
                return {
                    'success': True,
                    'file_path': str(file_path),
                    'filename': filename,
                    'doc_type': doc_type,
                    'storage_type': 'local'
                }
            
        except Exception as e:
            logger.error(f"Error saving image: {str(e)}")
            return {
                'success': False,
                'error': f'Failed to save image: {str(e)}'
            }
    
    def replace_image(self, session_id: str, doc_type: str, new_image_file) -> Dict[str, any]:
        """
        Replace an existing image in storage (local or S3)
        This deletes the old image and saves the new one
        
        Args:
            session_id: OCR session ID
            doc_type: Document type (bill, 9r, gatepass, anugya)
            new_image_file: New uploaded file object
            
        Returns:
            Dict with success status and file path
        """
        try:
            # First, try to delete existing image of this type
            existing_images = self.get_session_images(session_id)
            if doc_type in existing_images:
                try:
                    if self.use_s3:
                        # Delete from S3
                        self.s3_client.delete_object(
                            Bucket=self.bucket_name, 
                            Key=existing_images[doc_type]
                        )
                        logger.info(f"Deleted old {doc_type} image from S3: {existing_images[doc_type]}")
                    else:
                        # Delete local file
                        Path(existing_images[doc_type]).unlink(missing_ok=True)
                        logger.info(f"Deleted old {doc_type} image locally: {existing_images[doc_type]}")
                except Exception as delete_error:
                    logger.warning(f"Failed to delete old {doc_type} image: {delete_error}")
                    # Continue with saving new image even if delete failed
            
            # Now save the new image (this will overwrite if filename is same)
            return self.save_image(session_id, doc_type, new_image_file)
            
        except Exception as e:
            logger.error(f"Error replacing image: {str(e)}")
            return {
                'success': False,
                'error': f'Failed to replace image: {str(e)}'
            }
    
    def _get_content_type(self, file_extension: str) -> str:
        """
        Get MIME content type for file extension
        """
        content_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.pdf': 'application/pdf'
        }
        return content_types.get(file_extension.lower(), 'application/octet-stream')
    
    def get_session_images(self, session_id: str) -> Dict[str, str]:
        """
        Get all images for a session (local or S3)
        
        Args:
            session_id: OCR session ID
            
        Returns:
            Dict mapping doc_type to file path
        """
        images = {}
        
        if self.use_s3:
            # Get images from S3
            try:
                response = self.s3_client.list_objects_v2(
                    Bucket=self.bucket_name,
                    Prefix=f"{self.session_images_prefix}{session_id}_"
                )
                
                if 'Contents' in response:
                    for obj in response['Contents']:
                        key = obj['Key']
                        filename = key.split('/')[-1]  # Get filename from S3 key
                        parts = filename.split('_', 1)  # Split on first underscore
                        if len(parts) == 2:
                            doc_type = parts[1].split('.')[0]  # Remove extension
                            images[doc_type] = key
                            
            except ClientError as e:
                error_code = e.response['Error']['Code']
                error_message = e.response['Error']['Message']
                logger.error(f"S3 listing failed - Code: {error_code}, Message: {error_message}")
                return images
            except NoCredentialsError:
                logger.error("AWS credentials not found for S3 listing")
                return images
            except Exception as e:
                logger.error(f"Unexpected S3 listing error: {str(e)}")
                return images
        else:
            # Get images from local storage
            session_dir = self.session_images_path
            
            if not session_dir.exists():
                return images
            
            # Look for files matching pattern: {session_id}_{doc_type}.{ext}
            for file_path in session_dir.glob(f"{session_id}_*"):
                if file_path.is_file():
                    # Extract doc_type from filename
                    filename = file_path.name
                    parts = filename.split('_', 1)  # Split on first underscore
                    if len(parts) == 2:
                        doc_type = parts[1].split('.')[0]  # Remove extension
                        images[doc_type] = str(file_path)
        
        return images
    
    def check_required_documents(self, session_id: str, is_up_vehicle: bool = True, frontend_session_data: Dict = None) -> Dict[str, any]:
        """
        Check which documents are uploaded and determine if PDF can be generated.
        Now supports both image uploads and manual entry data.
        
        Args:
            session_id: OCR session ID
            is_up_vehicle: Whether this is a UP vehicle (determines required docs)
            
        Returns:
            Dict with status and missing documents
        """
        # Get uploaded images
        session_images = self.get_session_images(session_id)
        
        # Get manual entry data from database
        available_docs = set(session_images.keys())
        
        try:
            # Check if session exists in database with manual entry data
            session = OCRSession.objects.get(session_id=session_id)
            if session.documents_data:
                # Add document types that have manual entry data
                for doc_type, doc_data in session.documents_data.items():
                    if doc_data and isinstance(doc_data, dict):
                        # Check if the document has actual data (not empty)
                        if any(value for value in doc_data.values() if value):
                            available_docs.add(doc_type)
                            logger.info(f"Found manual entry data for {doc_type} in session {session_id}")
        except OCRSession.DoesNotExist:
            logger.warning(f"OCRSession {session_id} not found in database")
            # Use frontend-provided session data if available
            if frontend_session_data:
                logger.info(f"Using frontend-provided session data for document check")
                doc_mapping = {
                    'bill_data': 'bill',
                    'nine_hour_data': '9r',
                    'gate_pass_data': 'gatepass',
                    'anugya_patra_data': 'anugya'
                }
                for frontend_key, doc_type in doc_mapping.items():
                    doc_data = frontend_session_data.get(frontend_key)
                    if doc_data and isinstance(doc_data, dict):
                        # Check if the document has actual data (not empty)
                        if any(value for value in doc_data.values() if value):
                            available_docs.add(doc_type)
                            logger.info(f"Found frontend manual entry data for {doc_type}")
        except Exception as e:
            logger.error(f"Error checking OCRSession data: {e}")
        
        logger.info(f"Checking documents for session {session_id}: Images={session_images}, Available docs={available_docs}")
        
        # Required documents based on vehicle type
        if is_up_vehicle:
            # UP vehicles need: Bill, 9-Hour, Gate Pass
            required_docs = ['bill', '9r', 'gatepass']
        else:
            # Non-UP vehicles need: Bill, Anuyog Patra
            required_docs = ['bill', 'anugya']
            
        missing_docs = [doc for doc in required_docs if doc not in available_docs]
        can_generate_pdf = len(missing_docs) == 0
        
        logger.info(f"Required docs: {required_docs}, Available: {list(available_docs)}, Missing: {missing_docs}, Can generate: {can_generate_pdf}")
        
        return {
            'can_generate_pdf': can_generate_pdf,
            'uploaded_documents': list(available_docs),
            'missing_documents': missing_docs,
            'required_documents': required_docs,
            'is_up_vehicle': is_up_vehicle
        }
    
    def create_pdf_from_images(self, entry_id: str, session_id: str, is_up_vehicle: bool = True, bilti_data: Dict = None, frontend_session_data: Dict = None) -> Dict[str, any]:
        """
        Create PDF from session images and delete individual images (local or S3)
        
        Args:
            entry_id: Weight bridge entry ID
            session_id: OCR session ID
            is_up_vehicle: Whether this is a UP vehicle
            
        Returns:
            Dict with success status and PDF path
        """
        try:
            # Check if we can generate PDF
            doc_check = self.check_required_documents(session_id, is_up_vehicle, frontend_session_data)
            
            if not doc_check['can_generate_pdf']:
                missing_docs = ', '.join(doc_check['missing_documents'])
                return {
                    'success': False,
                    'error': f'Cannot generate PDF. Missing documents: {missing_docs}',
                    'missing_documents': doc_check['missing_documents']
                }
            
            session_images = self.get_session_images(session_id)
            
            # Get manual entry data from database or frontend
            session_data = None
            try:
                session = OCRSession.objects.get(session_id=session_id)
                session_data = session.documents_data
            except OCRSession.DoesNotExist:
                logger.warning(f"OCRSession {session_id} not found in database")
                # Use frontend-provided session data if available
                if frontend_session_data:
                    logger.info(f"Using frontend-provided session data for {session_id}")
                    session_data = {
                        'bill': frontend_session_data.get('bill_data', {}),
                        '9r': frontend_session_data.get('nine_hour_data', {}),
                        'gatepass': frontend_session_data.get('gate_pass_data', {}),
                        'anugya': frontend_session_data.get('anugya_patra_data', {})
                    }
            except Exception as e:
                logger.error(f"Error getting OCRSession data: {e}")
            
            # Create PDF filename
            pdf_filename = f"{entry_id}.pdf"
            
            if self.use_s3:
                # Create PDF locally first, then upload to S3
                temp_pdf_path = Path('/tmp') / pdf_filename
                temp_pdf_created = False
                
                try:
                    # Create PDF locally
                    self._create_pdf_file(temp_pdf_path, session_images, entry_id, session_id, bilti_data, session_data)
                    temp_pdf_created = True
                    
                    # Upload to S3
                    s3_key = f"{self.entry_pdfs_prefix}{pdf_filename}"
                    with open(temp_pdf_path, 'rb') as pdf_file:
                        self.s3_client.put_object(
                            Bucket=self.bucket_name,
                            Key=s3_key,
                            Body=pdf_file.read(),
                            ContentType='application/pdf'
                        )
                    
                    # Delete individual images from S3
                    self._delete_session_images(session_id)
                    
                    logger.info(f"PDF created and uploaded to S3: {s3_key}")
                    
                    return {
                        'success': True,
                        'pdf_path': s3_key,
                        'pdf_filename': pdf_filename,
                        'documents_used': list(session_images.keys()),
                        'storage_type': 's3'
                    }
                    
                except Exception as e:
                    logger.error(f"Error in S3 PDF creation: {str(e)}")
                    raise e
                    
                finally:
                    # Clean up temporary PDF file
                    if temp_pdf_created and temp_pdf_path.exists():
                        try:
                            temp_pdf_path.unlink()
                        except Exception as e:
                            logger.warning(f"Failed to cleanup temp PDF file {temp_pdf_path}: {str(e)}")
            else:
                # Local storage
                pdf_path = self.entry_pdfs_path / pdf_filename
                self._create_pdf_file(pdf_path, session_images, entry_id, session_id, bilti_data, session_data)
                
                # Delete individual images after successful PDF creation
                self._delete_session_images(session_id)
                
                logger.info(f"PDF created locally: {pdf_path}")
                
                return {
                    'success': True,
                    'pdf_path': str(pdf_path),
                    'pdf_filename': pdf_filename,
                    'documents_used': list(session_images.keys()),
                    'storage_type': 'local'
                }
            
        except Exception as e:
            logger.error(f"Error creating PDF: {str(e)}")
            return {
                'success': False,
                'error': f'Failed to create PDF: {str(e)}'
            }
    
    def _create_pdf_file(self, pdf_path: Path, session_images: Dict[str, str], entry_id: str, session_id: str, bilti_data: Dict = None, session_data: Dict = None):
        """
        Create PDF file from images (local or S3) and manual entry data - One image/data per page
        """
        # Create PDF canvas
        c = canvas.Canvas(str(pdf_path), pagesize=A4)
        width, height = A4
        
        # Add title page
        c.setFont("Helvetica-Bold", 18)
        c.drawString(50, height - 100, f"Weight Bridge Entry")
        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, height - 130, f"Entry ID: {entry_id}")
        c.drawString(50, height - 160, f"Session ID: {session_id}")
        c.drawString(50, height - 190, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Combine all available documents (images + manual entries)
        all_docs = set(session_images.keys())
        manual_docs = set()
        if session_data:
            for doc_type, doc_data in session_data.items():
                if doc_data and isinstance(doc_data, dict):
                    if any(value for value in doc_data.values() if value):
                        all_docs.add(doc_type)
                        if doc_type not in session_images:
                            manual_docs.add(doc_type)
        
        # Add document count
        c.setFont("Helvetica", 12)
        c.drawString(50, height - 220, f"Total Documents: {len(all_docs)}")
        
        # List all documents
        y_pos = height - 250
        for i, doc_type in enumerate(sorted(all_docs), 1):
            display_name = self._get_display_name(doc_type)
            entry_type = " (Manual Entry)" if doc_type in manual_docs else " (Scanned)"
            c.drawString(50, y_pos, f"{i}. {display_name}{entry_type}")
            y_pos -= 20
            
        # Add bilti information if available
        if bilti_data and not bilti_data.get('skipped', False):
            y_pos -= 10
            c.setFont("Helvetica-Bold", 12)
            c.drawString(50, y_pos, "Bilti Information:")
            y_pos -= 20
            
            c.setFont("Helvetica", 10)
            if bilti_data.get('bilti_no'):
                c.drawString(70, y_pos, f"Bilti Number: {bilti_data['bilti_no']}")
                y_pos -= 15
            if bilti_data.get('railway_station'):
                c.drawString(70, y_pos, f"Railway Station: {bilti_data['railway_station']}")
                y_pos -= 15
            if bilti_data.get('consignment_no'):
                c.drawString(70, y_pos, f"Consignment Number: {bilti_data['consignment_no']}")
                y_pos -= 15
            if bilti_data.get('date_of_dispatch'):
                c.drawString(70, y_pos, f"Date of Dispatch: {bilti_data['date_of_dispatch']}")
                y_pos -= 15
            
            if bilti_data.get('has_bilti_scan'):
                c.drawString(70, y_pos, "✓ Bilti document scan included")
            else:
                c.drawString(70, y_pos, "• Bilti data entered manually")
        elif bilti_data and bilti_data.get('skipped', False):
            y_pos -= 10
            c.setFont("Helvetica", 10)
            c.drawString(50, y_pos, "Bilti Information: Skipped")
        
        # Process all documents (images and manual entries) - one per page
        page_number = 2  # Start from page 2 (title page is page 1)
        total_pages = len(all_docs) + 1  # +1 for title page
        
        # Add bilti file page if it exists
        if bilti_data and bilti_data.get('has_bilti_scan') and bilti_data.get('file_data'):
            total_pages += 1
            
        for doc_type in sorted(all_docs):
            try:
                # Start new page for each document
                c.showPage()
                
                # Add document header
                c.setFont("Helvetica-Bold", 16)
                display_name = self._get_display_name(doc_type)
                entry_type = " (Manual Entry)" if doc_type in manual_docs else " (Scanned)"
                c.drawString(50, height - 50, f"{display_name} Document{entry_type}")
                
                # Add entry info
                c.setFont("Helvetica", 10)
                c.drawString(50, height - 80, f"Entry ID: {entry_id}")
                c.drawString(50, height - 100, f"Page {page_number} of {total_pages}")
                
                if doc_type in session_images:
                    # Process scanned image
                    image_path = session_images[doc_type]
                    
                    # Load image based on storage type
                    temp_image_path = None
                    try:
                        if self.use_s3 and image_path.startswith(self.session_images_prefix):
                            # Download from S3 to temporary file
                            # Get file extension from S3 key
                            file_extension = Path(image_path).suffix
                            if not file_extension:
                                file_extension = '.jpg'  # Default fallback
                            
                            temp_image_path = Path('/tmp') / f"{session_id}_{doc_type}{file_extension}"
                            self.s3_client.download_file(self.bucket_name, image_path, str(temp_image_path))
                            img = Image.open(temp_image_path)
                        else:
                            # Local file
                            img = Image.open(image_path)
                    finally:
                        # Clean up temp file if it was created
                        if temp_image_path and temp_image_path.exists():
                            try:
                                temp_image_path.unlink()
                            except Exception as e:
                                logger.warning(f"Failed to cleanup temp file {temp_image_path}: {str(e)}")
                    
                    img_reader = ImageReader(img)
                    
                    # Calculate image dimensions to fit on page with better margins
                    img_width, img_height = img.size
                    max_width = width - 80  # Better margins
                    max_height = height - 150  # More space for image
                    
                    # Scale image to fit while maintaining aspect ratio
                    scale = min(max_width / img_width, max_height / img_height)
                    new_width = img_width * scale
                    new_height = img_height * scale
                    
                    # Center image horizontally
                    x_pos = (width - new_width) / 2
                    y_pos = height - 150 - new_height
                    
                    # Draw image
                    c.drawImage(img_reader, x_pos, y_pos, width=new_width, height=new_height)
                    
                    # Add image info at bottom
                    c.setFont("Helvetica", 8)
                    c.drawString(50, 30, f"Original size: {img_width} x {img_height} pixels")
                    c.drawString(50, 15, f"Displayed size: {int(new_width)} x {int(new_height)} pixels")
                
                elif session_data and doc_type in session_data:
                    # Process manual entry data
                    doc_data = session_data[doc_type]
                    
                    c.setFont("Helvetica-Bold", 14)
                    c.drawString(50, height - 130, "Manual Entry Data:")
                    
                    c.setFont("Helvetica", 12)
                    y_pos = height - 160
                    
                    # Display document data fields
                    for field_name, field_value in doc_data.items():
                        if field_value:  # Only show non-empty fields
                            # Convert field names to display names
                            display_field = field_name.replace('_', ' ').title()
                            c.drawString(70, y_pos, f"{display_field}: {field_value}")
                            y_pos -= 25
                            
                            if y_pos < 50:  # Start new column if running out of space
                                y_pos = height - 160
                                # Could add another column here if needed
                
                page_number += 1
                
            except Exception as e:
                logger.error(f"Error adding document {doc_type} to PDF: {str(e)}")
                # Continue with other documents
                continue
        
        # Add bilti file page if uploaded
        if bilti_data and bilti_data.get('has_bilti_scan') and bilti_data.get('file_data'):
            try:
                c.showPage()
                
                # Add bilti header
                c.setFont("Helvetica-Bold", 16)
                c.drawString(50, height - 50, f"Bilti Document (Uploaded)")
                
                # Add entry info
                c.setFont("Helvetica", 10)
                c.drawString(50, height - 80, f"Entry ID: {entry_id}")
                c.drawString(50, height - 100, f"Page {page_number} of {total_pages}")
                
                # Decode base64 image data
                import base64
                import io
                
                file_data = bilti_data['file_data']
                if file_data.startswith('data:'):
                    # Remove data URL prefix (e.g., "data:image/jpeg;base64,")
                    file_data = file_data.split(',')[1]
                
                image_data = base64.b64decode(file_data)
                img = Image.open(io.BytesIO(image_data))
                img_reader = ImageReader(img)
                
                # Calculate image dimensions to fit on page
                img_width, img_height = img.size
                max_width = width - 80
                max_height = height - 150
                
                scale = min(max_width / img_width, max_height / img_height)
                new_width = img_width * scale
                new_height = img_height * scale
                
                # Center image
                x_pos = (width - new_width) / 2
                y_pos = height - 150 - new_height
                
                # Draw bilti image
                c.drawImage(img_reader, x_pos, y_pos, width=new_width, height=new_height)
                
                # Add file info
                c.setFont("Helvetica", 8)
                c.drawString(50, 30, f"File: {bilti_data.get('file_name', 'bilti_document')}")
                c.drawString(50, 15, f"Size: {bilti_data.get('file_size', 'unknown')} bytes")
                
            except Exception as e:
                logger.error(f"Error adding bilti document to PDF: {str(e)}")
        
        c.save()
    
    def _get_display_name(self, doc_type: str) -> str:
        """Get display name for document type"""
        if doc_type == 'gatepass':
            return 'GATE PASS'
        elif doc_type == 'anugya':
            return 'ANUYOG PATRA'
        elif doc_type == '9r':
            return '9-HOUR FORM'
        elif doc_type == 'bill':
            return 'BILL'
        elif doc_type == 'truck' or doc_type == 'TRUCK_IMAGE':
            return 'TRUCK IMAGE'
        else:
            return doc_type.upper()
    
    def _delete_session_images(self, session_id: str):
        """
        Delete all images for a session (local or S3)
        """
        session_images = self.get_session_images(session_id)
        
        for image_path in session_images.values():
            try:
                if self.use_s3 and image_path.startswith(self.session_images_prefix):
                    # Delete from S3
                    self.s3_client.delete_object(Bucket=self.bucket_name, Key=image_path)
                    logger.info(f"Deleted image from S3: {image_path}")
                else:
                    # Delete local file
                    Path(image_path).unlink()
                    logger.info(f"Deleted local image: {image_path}")
            except Exception as e:
                logger.error(f"Error deleting image {image_path}: {str(e)}")
    
    def get_pdf_path(self, entry_id: str) -> Optional[str]:
        """
        Get PDF path for an entry (local or S3)
        
        Args:
            entry_id: Weight bridge entry ID
            
        Returns:
            PDF file path if exists, None otherwise
        """
        pdf_filename = f"{entry_id}.pdf"
        
        if self.use_s3:
            # Check if PDF exists in S3
            s3_key = f"{self.entry_pdfs_prefix}{pdf_filename}"
            try:
                self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
                return s3_key
            except ClientError as e:
                if e.response['Error']['Code'] == '404':
                    return None
                else:
                    logger.error(f"Error checking S3 PDF: {str(e)}")
                    return None
        else:
            # Check local file
            pdf_path = self.entry_pdfs_path / pdf_filename
            return str(pdf_path) if pdf_path.exists() else None
    
    def delete_pdf(self, entry_id: str) -> bool:
        """
        Delete PDF for an entry (local or S3)
        
        Args:
            entry_id: Weight bridge entry ID
            
        Returns:
            True if deleted, False if not found
        """
        pdf_filename = f"{entry_id}.pdf"
        
        if self.use_s3:
            # Delete from S3
            s3_key = f"{self.entry_pdfs_prefix}{pdf_filename}"
            try:
                self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
                logger.info(f"Deleted PDF from S3: {s3_key}")
                return True
            except ClientError as e:
                if e.response['Error']['Code'] == 'NoSuchKey':
                    return False
                else:
                    logger.error(f"Error deleting S3 PDF: {str(e)}")
                    return False
        else:
            # Delete local file
            pdf_path = self.entry_pdfs_path / pdf_filename
            if pdf_path.exists():
                pdf_path.unlink()
                logger.info(f"Deleted local PDF: {pdf_path}")
                return True
            return False


# Global instance
image_storage_service = ImageStorageService()
