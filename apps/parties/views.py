from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q

from .models import Party
from .serializers import (
    PartySerializer,
    PartyDropdownSerializer,
    PartyCreateSerializer,
    PartyUpdateSerializer
)


class PartyViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing parties with full CRUD operations.
    
    Provides:
    - List parties with pagination, search, and filtering
    - Create new party
    - Retrieve party details
    - Update party (full and partial)
    - Delete party
    - Search parties
    - Dropdown data for forms
    """
    
    queryset = Party.objects.all()
    serializer_class = PartySerializer
    permission_classes = [IsAuthenticated]
    
    # Enable filtering, searching, and ordering
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['state', 'country', 'registration_type']  # Filter fields
    search_fields = ['particulars', 'gstin_uin', 'pan_it_no', 'address', 'state']  # Search fields
    ordering_fields = ['particulars', 'state', 'created_at', 'updated_at']  # Allowed ordering fields
    ordering = ['created_at']  # Default ordering by creation date
    
    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'create':
            return PartyCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return PartyUpdateSerializer
        elif self.action == 'dropdown':
            return PartyDropdownSerializer
        return PartySerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new party with validation."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        party = serializer.save()
        
        # Return full party data
        response_serializer = PartySerializer(party)
        return Response(
            {
                'success': True,
                'message': 'Party created successfully',
                'data': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )
    
    def list(self, request, *args, **kwargs):
        """List parties with enhanced response format."""
        response = super().list(request, *args, **kwargs)
        
        return Response({
            'success': True,
            'data': response.data
        })
    
    def retrieve(self, request, *args, **kwargs):
        """Retrieve party details with enhanced response."""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def update(self, request, *args, **kwargs):
        """Update party with validation."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()    #uses kwargs to get the party_id from the url # it returns the party object with the given party_id
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        party = serializer.save()
        
        # Return full party data
        response_serializer = PartySerializer(party)
        return Response({
            'success': True,
            'message': 'Party updated successfully',
            'data': response_serializer.data
        })
    
    def destroy(self, request, *args, **kwargs):
        """Delete party."""
        instance = self.get_object()
        party_name = instance.particulars
        instance.delete()
        
        return Response({
            'success': True,
            'message': f'Party "{party_name}" deleted successfully'
        }, status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=False, methods=['get'], url_path='dropdown')
    def dropdown(self, request):
        """Get parties data for dropdown/select options."""
        parties = self.get_queryset().order_by('particulars')
        serializer = self.get_serializer(parties, many=True)
        
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'], url_path='search')
    def search_parties(self, request):
        """Advanced search for parties."""
        query = request.query_params.get('q', '')
        
        if not query:
            return Response({
                'success': False,
                'message': 'Search query parameter "q" is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Search across multiple fields
        parties = self.get_queryset().filter(
            Q(particulars__icontains=query) |
            Q(gstin_uin__icontains=query) |
            Q(pan_it_no__icontains=query) |
            Q(address__icontains=query) |
            Q(state__icontains=query)
        ).distinct()
        
        # Apply pagination
        page = self.paginate_queryset(parties)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response({
                'success': True,
                'data': serializer.data,
                'query': query
            })
        
        serializer = self.get_serializer(parties, many=True)
        return Response({
            'success': True,
            'data': serializer.data,
            'query': query,
            'count': parties.count()
        })
    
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

