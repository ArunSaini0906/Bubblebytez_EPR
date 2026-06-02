import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../services/api_client.dart';

enum UserRole {
  superAdmin,
  admin,
  teacher,
  student,
  parent,
  staff,
  librarian,
  accountant,
  hr,
  transportManager
}

class AuthProvider extends ChangeNotifier {
  static const _storage = FlutterSecureStorage();
  bool _isLoggedIn = false;
  UserRole? _role;
  String _userName = '';
  String _email = '';
  String _token = '';
  String _refreshToken = '';
  String _lastError = '';
  bool _restoring = true;

  bool get isLoggedIn => _isLoggedIn;
  UserRole? get role => _role;
  String get userName => _userName;
  String get email => _email;
  String get token => _token;
  String get refreshToken => _refreshToken;
  String get lastError => _lastError;
  bool get restoring => _restoring;

  AuthProvider() {
    restoreSession();
  }

  Future<void> restoreSession() async {
    try {
      final storedRefresh = await _storage.read(key: 'refresh_token') ?? '';
      if (storedRefresh.isEmpty) {
        _restoring = false;
        notifyListeners();
        return;
      }
      final data = await ApiClient.refresh(storedRefresh);
      _applySession(data);
      await _persistSession();
    } catch (error) {
      await _storage.deleteAll();
      _isLoggedIn = false;
      _token = '';
      _refreshToken = '';
      _lastError = error.toString().replaceFirst('Exception: ', '');
    } finally {
      _restoring = false;
      notifyListeners();
    }
  }

  Future<bool> login(String email, String password) async {
    try {
      final data = await ApiClient.login(email, password);
      _applySession(data, fallbackEmail: email);
      await _persistSession();
      _lastError = '';
      notifyListeners();
      return true;
    } catch (error) {
      _lastError = error.toString().replaceFirst('Exception: ', '');
      _isLoggedIn = false;
      _token = '';
      notifyListeners();
      return false;
    }
  }

  void logout() {
    _storage.deleteAll();
    _isLoggedIn = false;
    _role = null;
    _userName = '';
    _email = '';
    _token = '';
    _refreshToken = '';
    _lastError = '';
    notifyListeners();
  }

  void _applySession(Map<String, dynamic> data,
      {String? fallbackEmail, UserRole? fallbackRole}) {
    final user = data['user'] as Map<String, dynamic>;
    _isLoggedIn = true;
    _role =
        _parseRole(user['role'] as String? ?? fallbackRole?.name ?? 'STUDENT');
    _email = user['email'] as String? ?? fallbackEmail ?? '';
    _userName = user['name'] as String? ?? _email;
    _token =
        (data['token'] as String?) ?? (data['access_token'] as String?) ?? '';
    _refreshToken = data['refresh_token'] as String? ??
        data['refreshToken'] as String? ??
        '';
  }

  Future<void> _persistSession() async {
    await _storage.write(key: 'refresh_token', value: _refreshToken);
    await _storage.write(key: 'access_token', value: _token);
    await _storage.write(key: 'email', value: _email);
  }

  UserRole _parseRole(String role) {
    switch (role.toUpperCase()) {
      case 'ADMIN':
        return UserRole.admin;
      case 'SUPER_ADMIN':
        return UserRole.superAdmin;
      case 'TEACHER':
        return UserRole.teacher;
      case 'STUDENT':
        return UserRole.student;
      case 'PARENT':
        return UserRole.parent;
      case 'STAFF':
        return UserRole.staff;
      case 'LIBRARIAN':
        return UserRole.librarian;
      case 'ACCOUNTANT':
        return UserRole.accountant;
      case 'HR':
        return UserRole.hr;
      case 'TRANSPORT_MANAGER':
      case 'BUS_OPERATOR':
        return UserRole.transportManager;
      default:
        return UserRole.student;
    }
  }
}
