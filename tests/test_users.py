import json
import pytest
import uuid
from unittest.mock import patch, MagicMock
from datetime import datetime
from src.api.users import lambda_handler


class TestUsersLambdaHandler:
    
    @patch('src.api.users.ddbTable')
    def test_get_all_users_success(self, mock_table):
        # Arrange
        mock_table.scan.return_value = {
            'Items': [
                {'userid': '123', 'name': 'John Doe'},
                {'userid': '456', 'name': 'Jane Smith'}
            ]
        }
        event = {
            'httpMethod': 'GET',
            'resource': '/users'
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert len(body) == 2
        assert body[0]['userid'] == '123'
        mock_table.scan.assert_called_once_with(Select='ALL_ATTRIBUTES')

    @patch('src.api.users.ddbTable')
    def test_get_user_by_id_success(self, mock_table):
        # Arrange
        mock_table.get_item.return_value = {
            'Item': {'userid': '123', 'name': 'John Doe'}
        }
        event = {
            'httpMethod': 'GET',
            'resource': '/users/{userid}',
            'pathParameters': {'userid': '123'}
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['userid'] == '123'
        mock_table.get_item.assert_called_once_with(Key={'userid': '123'})

    @patch('src.api.users.ddbTable')
    def test_get_user_by_id_not_found(self, mock_table):
        # Arrange
        mock_table.get_item.return_value = {}
        event = {
            'httpMethod': 'GET',
            'resource': '/users/{userid}',
            'pathParameters': {'userid': '999'}
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body == {}

    @patch('src.api.users.ddbTable')
    @patch('src.api.users.uuid.uuid1')
    @patch('src.api.users.datetime')
    def test_create_user_success(self, mock_datetime, mock_uuid, mock_table):
        # Arrange
        mock_datetime.now.return_value.isoformat.return_value = '2023-01-01T00:00:00'
        mock_uuid.return_value = 'generated-uuid'
        event = {
            'httpMethod': 'POST',
            'resource': '/users',
            'body': json.dumps({'name': 'New User', 'email': 'new@example.com'})
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['name'] == 'New User'
        assert body['userid'] == 'generated-uuid'
        assert body['timestamp'] == '2023-01-01T00:00:00'
        mock_table.put_item.assert_called_once()

    @patch('src.api.users.ddbTable')
    @patch('src.api.users.datetime')
    def test_create_user_with_existing_id(self, mock_datetime, mock_table):
        # Arrange
        mock_datetime.now.return_value.isoformat.return_value = '2023-01-01T00:00:00'
        event = {
            'httpMethod': 'POST',
            'resource': '/users',
            'body': json.dumps({'userid': 'existing-id', 'name': 'User'})
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['userid'] == 'existing-id'

    @patch('src.api.users.ddbTable')
    @patch('src.api.users.datetime')
    def test_update_user_success(self, mock_datetime, mock_table):
        # Arrange
        mock_datetime.now.return_value.isoformat.return_value = '2023-01-01T00:00:00'
        event = {
            'httpMethod': 'PUT',
            'resource': '/users/{userid}',
            'pathParameters': {'userid': '123'},
            'body': json.dumps({'name': 'Updated User'})
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body['userid'] == '123'
        assert body['name'] == 'Updated User'
        assert body['timestamp'] == '2023-01-01T00:00:00'
        mock_table.put_item.assert_called_once()

    @patch('src.api.users.ddbTable')
    def test_delete_user_success(self, mock_table):
        # Arrange
        event = {
            'httpMethod': 'DELETE',
            'resource': '/users/{userid}',
            'pathParameters': {'userid': '123'}
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 200
        body = json.loads(response['body'])
        assert body == {}
        mock_table.delete_item.assert_called_once_with(Key={'userid': '123'})

    def test_unsupported_route(self):
        # Arrange
        event = {
            'httpMethod': 'PATCH',
            'resource': '/users'
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert body['Message'] == 'Unsupported route'

    @patch('src.api.users.ddbTable')
    def test_database_error_handling(self, mock_table):
        # Arrange
        mock_table.scan.side_effect = Exception('Database connection failed')
        event = {
            'httpMethod': 'GET',
            'resource': '/users'
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'Error:' in body

    def test_malformed_json_error(self):
        # Arrange
        event = {
            'httpMethod': 'POST',
            'resource': '/users',
            'body': 'invalid json'
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['statusCode'] == 400
        body = json.loads(response['body'])
        assert 'Error:' in body

    def test_response_headers(self):
        # Arrange
        event = {
            'httpMethod': 'PATCH',
            'resource': '/users'
        }
        
        # Act
        response = lambda_handler(event, {})
        
        # Assert
        assert response['headers']['Content-Type'] == 'application/json'
        assert response['headers']['Access-Control-Allow-Origin'] == '*'