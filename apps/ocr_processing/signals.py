from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.weight_bridge.models import WeightBridgeEntry
from .models import OCRSession
from .database_service import OCRDatabaseService
import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender=WeightBridgeEntry)
def delete_ocr_session_on_weight_bridge_entry(sender, instance, created, **kwargs):
    """
    Delete OCR session when a weight bridge entry is created
    """
    if created:
        vehicle_no = instance.vehicle_no
        logger.info(f"Weight bridge entry created for vehicle {vehicle_no}, deleting related OCR sessions")
        
        try:
            # Find and delete OCR sessions for this vehicle
            deleted_sessions = OCRSession.objects.filter(
                vehicle_number=vehicle_no,
                weight_bridge_entry_created=False  # Only delete sessions that haven't been processed yet
            )
            
            session_count = deleted_sessions.count()
            if session_count > 0:
                # Log the sessions being deleted
                session_ids = list(deleted_sessions.values_list('session_id', flat=True))
                logger.info(f"Deleting {session_count} OCR sessions for vehicle {vehicle_no}: {session_ids}")
                
                # Delete the sessions
                deleted_sessions.delete()
                logger.info(f"Successfully deleted {session_count} OCR sessions for vehicle {vehicle_no}")
            else:
                logger.info(f"No OCR sessions found to delete for vehicle {vehicle_no}")
                
        except Exception as e:
            logger.error(f"Error deleting OCR sessions for vehicle {vehicle_no}: {str(e)}")