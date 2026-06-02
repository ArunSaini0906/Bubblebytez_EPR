import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../core/api_config.dart';

class ApiClient {
  static Uri _uri(String path, [Map<String, dynamic>? query]) {
    final uri = Uri.parse('${ApiConfig.baseUrl}$path');
    if (query == null || query.isEmpty) return uri;
    return uri.replace(
      queryParameters:
          query.map((key, value) => MapEntry(key, value.toString())),
    );
  }

  static Map<String, String> _headers([String? token]) => {
        'Content-Type': 'application/json',
        if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
      };

  static Future<Map<String, dynamic>> login(
      String email, String password) async {
    debugPrint(
        '[ApiClient] POST /auth/login baseUrl=${ApiConfig.baseUrl} email=$email');
    final response = await http.post(
      _uri('/auth/login'),
      headers: _headers(),
      body: jsonEncode({'email': email, 'password': password}),
    );
    return _decode(response, '/auth/login');
  }

  static Future<Map<String, dynamic>> refresh(String refreshToken) async {
    debugPrint('[ApiClient] POST /auth/refresh baseUrl=${ApiConfig.baseUrl}');
    final response = await http.post(
      _uri('/auth/refresh'),
      headers: _headers(),
      body: jsonEncode({'refresh_token': refreshToken}),
    );
    return _decode(response, '/auth/refresh');
  }

  static Future<Map<String, dynamic>> dashboard(String token) async {
    final response =
        await http.get(_uri('/dashboard'), headers: _headers(token));
    return _decode(response, '/dashboard');
  }

  static Future<Map<String, dynamic>> operationsAnalytics(String token) async {
    final response =
        await http.get(_uri('/analytics/operations'), headers: _headers(token));
    return _decode(response, '/analytics/operations');
  }

  static Future<Map<String, dynamic>> platformAnalytics(String token) async {
    final response =
        await http.get(_uri('/analytics/platform'), headers: _headers(token));
    return _decode(response, '/analytics/platform');
  }

  static Future<List<dynamic>> realtimeEvents(String token,
      {String? channels, int afterId = 0}) async {
    final response = await http.get(
      _uri('/realtime/events', {
        'after_id': afterId,
        if (channels != null && channels.isNotEmpty) 'channels': channels,
      }),
      headers: _headers(token),
    );
    return _decodeList(response, '/realtime/events');
  }

  static Future<List<dynamic>> schools(String token) async {
    final response = await http.get(_uri('/schools'), headers: _headers(token));
    return _decodeList(response, '/schools');
  }

  static Future<List<dynamic>> classes(String token, {int? schoolId}) async {
    final response = await http.get(
      _uri('/classes', {if (schoolId != null) 'school_id': schoolId}),
      headers: _headers(token),
    );
    return _decodeList(response, '/classes');
  }

  static Future<List<dynamic>> sections(String token, int classId) async {
    final response = await http.get(
      _uri('/sections', {'class_id': classId}),
      headers: _headers(token),
    );
    return _decodeList(response, '/sections');
  }

  static Future<List<dynamic>> students(String token,
      {int? sectionId, int? schoolId}) async {
    final response = await http.get(
      _uri('/students', {
        if (sectionId != null) 'section_id': sectionId,
        if (schoolId != null) 'school_id': schoolId,
      }),
      headers: _headers(token),
    );
    return _decodeList(response, '/students');
  }

  static Future<Map<String, dynamic>> createStudent(
      String token, Map<String, dynamic> payload) async {
    final response = await http.post(
      _uri('/students'),
      headers: _headers(token),
      body: jsonEncode(payload),
    );
    return _decode(response, '/students');
  }

  static Future<List<dynamic>> transportRoutes(String token) async {
    final response =
        await http.get(_uri('/transport/routes'), headers: _headers(token));
    return _decodeList(response, '/transport/routes');
  }

  static Future<Map<String, dynamic>> optimizeTransport(String token,
      {int? capacity}) async {
    final response = await http.post(
      _uri('/transport/optimize'),
      headers: _headers(token),
      body: jsonEncode({if (capacity != null) 'bus_capacity': capacity}),
    );
    return _decode(response, '/transport/optimize');
  }

  static Future<Map<String, dynamic>> nlpQuery(
      String token, String query) async {
    final response = await http.post(
      _uri('/nlp/query'),
      headers: _headers(token),
      body: jsonEncode({'query': query}),
    );
    return _decode(response, '/nlp/query');
  }

  static Future<Map<String, dynamic>> assistant(String token, String message,
      {String? task, int? schoolId}) async {
    final response = await http.post(
      _uri('/ai/assistant'),
      headers: _headers(token),
      body: jsonEncode({
        'message': message,
        if (task != null) 'task': task,
        if (schoolId != null) 'school_id': schoolId,
      }),
    );
    return _decode(response, '/ai/assistant');
  }

  static Future<Map<String, dynamic>> createExam(
      String token, Map<String, dynamic> payload) async {
    final response = await http.post(
      _uri('/exams'),
      headers: _headers(token),
      body: jsonEncode(payload),
    );
    return _decode(response, '/exams');
  }

  static Future<Map<String, dynamic>> saveMarks(
      String token, int examId, List<Map<String, dynamic>> marks) async {
    final response = await http.post(
      _uri('/exams/$examId/marks'),
      headers: _headers(token),
      body: jsonEncode({'marks': marks}),
    );
    return _decode(response, '/exams/$examId/marks');
  }

  static Future<Map<String, dynamic>> generateReportCards(
      String token, int examId) async {
    final response = await http.post(
      _uri('/report-cards/generate'),
      headers: _headers(token),
      body: jsonEncode({'examId': examId, 'publish': true}),
    );
    return _decode(response, '/report-cards/generate');
  }

  static Future<List<dynamic>> reportCards(String token,
      {int? examId, int? studentId}) async {
    final response = await http.get(
      _uri('/report-cards', {
        if (examId != null) 'exam_id': examId,
        if (studentId != null) 'student_id': studentId,
      }),
      headers: _headers(token),
    );
    return _decodeList(response, '/report-cards');
  }

  static Map<String, dynamic> _decode(http.Response response, String path) {
    final body =
        response.body.isEmpty ? <String, dynamic>{} : jsonDecode(response.body);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail =
          body is Map<String, dynamic> ? body['detail'] ?? body['error'] : null;
      debugPrint(
          '[ApiClient] $path failed status=${response.statusCode} error=$detail body=${response.body}');
      throw Exception(detail ?? 'Request failed with ${response.statusCode}');
    }
    return body as Map<String, dynamic>;
  }

  static List<dynamic> _decodeList(http.Response response, String path) {
    final body =
        response.body.isEmpty ? <dynamic>[] : jsonDecode(response.body);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail =
          body is Map<String, dynamic> ? body['detail'] ?? body['error'] : null;
      debugPrint(
          '[ApiClient] $path failed status=${response.statusCode} error=$detail body=${response.body}');
      throw Exception(detail ?? 'Request failed with ${response.statusCode}');
    }
    return body as List<dynamic>;
  }
}
