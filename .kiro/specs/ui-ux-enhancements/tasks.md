# Implementation Plan

- [ ] 1. Database schema updates and backend foundation
  - Add `original_content` TEXT field to `syllabi` table via Alembic migration
  - Add `description` TEXT, `status` VARCHAR(20), and `published_at` TIMESTAMP fields to `quizzes` table
  - Create database indexes for quiz status field
  - _Requirements: 1.1, 1.3, 4.4, 4.8_

- [ ] 2. Implement syllabus content management backend
  - [ ] 2.1 Create PATCH endpoint `/api/syllabi/{id}` for updating syllabus content
    - Validate user ownership
    - Sanitize input content
    - Update `original_content` field
    - Return updated syllabus data
    - _Requirements: 1.3_
  
  - [ ] 2.2 Create POST endpoint `/api/syllabi/{id}/ai-chat` for AI-assisted conversations
    - Accept message and context parameters
    - Use syllabus content as context for AI
    - Integrate with existing AI adapter system
    - Return AI response
    - _Requirements: 1.4, 1.5_
  
  - [ ] 2.3 Update syllabus parsing logic to extract and store original content
    - Modify document_parsers.py to extract raw text
    - Store extracted text in `original_content` field during upload
    - _Requirements: 1.1_

- [ ] 3. Implement avatar upload backend
  - [ ] 3.1 Create POST endpoint `/api/users/avatar` for avatar upload
    - Accept multipart/form-data with image file
    - Validate file format (JPEG, PNG, GIF)
    - Validate file size (max 5MB)
    - Generate unique filename using UUID
    - _Requirements: 3.1, 3.2_
  
  - [ ] 3.2 Implement image processing and storage
    - Use Pillow to resize image to 200x200px
    - Maintain aspect ratio with center crop
    - Save to `uploads/avatars/` directory
    - Update user's `avatar_url` field
    - Return avatar URL
    - _Requirements: 3.3, 3.4_
  
  - [ ] 3.3 Create DELETE endpoint `/api/users/avatar` for removing avatar
    - Delete avatar file from filesystem
    - Set user's `avatar_url` to NULL
    - _Requirements: 3.4_

- [ ] 4. Implement AI task management backend
  - [ ] 4.1 Create GET endpoint `/api/ai-tasks` for listing user's tasks
    - Support pagination (page, page_size parameters)
    - Support filtering by status
    - Support sorting by created_at
    - Return task list with metadata
    - _Requirements: 2.2, 2.3_
  
  - [ ] 4.2 Create GET endpoint `/api/ai-tasks/{id}` for task details
    - Return complete task information
    - Include input_data and result_data
    - _Requirements: 2.4_
  
  - [ ] 4.3 Create DELETE endpoint `/api/ai-tasks/{id}` for removing completed tasks
    - Only allow deletion of completed or failed tasks
    - Verify user ownership
    - _Requirements: 2.7_
  
  - [ ] 4.4 Ensure all AI generation tasks create AITask records
    - Update teaching_material_tasks.py to create AITask
    - Update exercise_tasks.py to create AITask
    - Update course_design_tasks.py to create AITask
    - Emit WebSocket progress updates
    - _Requirements: 2.2, 2.6_

- [ ] 5. Implement quiz management backend
  - [ ] 5.1 Create POST endpoint `/api/quizzes/from-exercises` for creating quiz from selected exercises
    - Accept title, description, poetry_id, exercise_ids, time_limit
    - Validate all exercise_ids exist
    - Create quiz with status 'draft'
    - Create quiz_questions associations
    - Return quiz details
    - _Requirements: 4.1, 4.2, 4.4_
  
  - [ ] 5.2 Create POST endpoint `/api/quizzes/import` for importing exercises from file
    - Accept multipart/form-data with CSV/JSON file
    - Parse file and validate format
    - Create exercises if they don't exist
    - Create quiz with imported exercises
    - _Requirements: 4.3, 4.4_
  
  - [ ] 5.3 Update GET endpoint `/api/quizzes` to support filtering and enhanced data
    - Add status filter parameter
    - Add search by title parameter
    - Include exercise count in response
    - Include status and published_at fields
    - _Requirements: 4.5_
  
  - [ ] 5.4 Update GET endpoint `/api/quizzes/{id}` to include full exercise details
    - Return quiz with all associated exercises
    - Include exercise content, options, answers
    - _Requirements: 4.6_
  
  - [ ] 5.5 Create PATCH endpoint `/api/quizzes/{id}` for updating quiz
    - Allow updating title, description, time_limit
    - Allow updating exercise selection and order
    - Only allow editing drafts or unpublished quizzes
    - _Requirements: 4.6_
  
  - [ ] 5.6 Create DELETE endpoint `/api/quizzes/{id}` for deleting quiz
    - Only allow deletion of draft quizzes
    - Show confirmation requirement in error message
    - Delete associated quiz_questions
    - _Requirements: 4.7_
  
  - [ ] 5.7 Create POST endpoint `/api/quizzes/{id}/publish` for publishing quiz
    - Change status from 'draft' to 'published'
    - Set published_at timestamp
    - Prevent further editing without unpublishing
    - _Requirements: 4.8_
  
  - [ ] 5.8 Create POST endpoint `/api/quizzes/{id}/unpublish` for unpublishing quiz
    - Change status from 'published' to 'draft'
    - Clear published_at timestamp
    - Allow editing again
    - _Requirements: 4.9_

- [ ] 6. Implement syllabus content management frontend
  - [ ] 6.1 Enhance SyllabusDetail.vue with content editor
    - Add editable textarea for original_content
    - Integrate MarkdownEditor component
    - Add save button with loading state
    - Implement auto-save functionality (debounced)
    - Show save status indicator
    - _Requirements: 1.1, 1.2_
  
  - [ ] 6.2 Add AI chat interface to SyllabusDetail.vue
    - Create chat message input box
    - Display message history
    - Show context indicator (using syllabus)
    - Integrate with AI chat API
    - Handle loading and error states
    - _Requirements: 1.4, 1.5_

- [ ] 7. Implement AI task management frontend
  - [ ] 7.1 Create AITaskManager.vue component
    - Display task list with cards
    - Show task type, status, progress
    - Implement status filter (all, pending, processing, completed, failed)
    - Add pagination controls
    - Show created and completed timestamps
    - _Requirements: 2.1, 2.3, 2.4_
  
  - [ ] 7.2 Implement real-time task updates via WebSocket
    - Listen to task_update events
    - Update task status and progress in real-time
    - Show notifications on task completion
    - _Requirements: 2.6, 2.7_
  
  - [ ] 7.3 Add task action buttons
    - View result button (navigate to result page)
    - Delete button for completed/failed tasks
    - Retry button for failed tasks
    - _Requirements: 2.7_
  
  - [ ] 7.4 Integrate task manager into navigation
    - Add "任务中心" menu item under AI generation submenu
    - Add badge showing active task count
    - Update router configuration
    - _Requirements: 2.1_

- [ ] 8. Implement avatar upload frontend
  - [ ] 8.1 Create AvatarUpload component
    - File input with drag-and-drop support
    - Image preview before upload
    - Upload progress indicator
    - Validate file type and size on client side
    - _Requirements: 3.1, 3.2_
  
  - [ ] 8.2 Enhance Profile.vue with avatar management
    - Integrate AvatarUpload component
    - Show current avatar or default placeholder
    - Add remove avatar button
    - Handle upload success and errors
    - _Requirements: 3.4, 3.6_
  
  - [ ] 8.3 Update Layout.vue to display user avatar
    - Show avatar in navigation bar user section
    - Use default icon as fallback
    - Ensure avatar loads from correct URL
    - _Requirements: 3.5_

- [ ] 9. Implement quiz management frontend
  - [ ] 9.1 Redesign QuizCreate.vue with multi-step form
    - Step 1: Basic info (title, description, poetry selection, time limit)
    - Step 2: Exercise selection interface
    - Step 3: Review and save
    - Add step navigation
    - _Requirements: 4.1, 4.4_
  
  - [ ] 9.2 Create ExerciseSelector component
    - Display exercise library with filters (type, difficulty)
    - Multi-select with checkboxes
    - Preview selected exercises
    - Show exercise count
    - _Requirements: 4.2_
  
  - [ ] 9.3 Add exercise import functionality to QuizCreate.vue
    - File upload input for CSV/JSON
    - Parse and validate file format
    - Show preview of imported exercises
    - Handle import errors
    - _Requirements: 4.3_
  
  - [ ] 9.4 Create QuizManagement.vue for quiz list
    - Display quiz table with columns (title, status, exercise count, created date)
    - Add status filter (all, draft, published)
    - Add search by title
    - Add action buttons (edit, delete, publish/unpublish)
    - _Requirements: 4.5_
  
  - [ ] 9.5 Create QuizEditor.vue for editing quizzes
    - Edit quiz metadata (title, description, time limit)
    - Reorder exercises with drag-and-drop
    - Add/remove exercises
    - Preview quiz
    - Save changes
    - _Requirements: 4.6_
  
  - [ ] 9.6 Implement quiz publish/unpublish workflow
    - Add publish button to draft quizzes
    - Add unpublish button to published quizzes
    - Show confirmation dialogs
    - Update quiz status in UI
    - Disable editing for published quizzes
    - _Requirements: 4.8, 4.9_
  
  - [ ] 9.7 Implement quiz deletion with confirmation
    - Show confirmation dialog with warning
    - Only allow deletion of drafts
    - Remove quiz from list on success
    - _Requirements: 4.7_

- [ ] 10. Implement fixed navigation and footer updates
  - [ ] 10.1 Update Layout.vue CSS for fixed navigation
    - Add `position: fixed` to header
    - Set appropriate z-index
    - Add padding-top to main content area
    - Test on all pages for overlap issues
    - _Requirements: 5.1, 5.2, 5.3_
  
  - [ ] 10.2 Update footer copyright year
    - Change "© 2024" to "© 2025" in Layout.vue
    - _Requirements: 5.4_

- [ ] 11. Implement responsive layout optimization
  - [ ] 11.1 Update global CSS with responsive variables
    - Define CSS variables for spacing, breakpoints
    - Set consistent max-width for containers
    - Add responsive font sizes
    - _Requirements: 6.2, 6.7_
  
  - [ ] 11.2 Align navigation and content widths in Layout.vue
    - Use same max-width for header-content and layout-main
    - Ensure consistent padding
    - Test alignment on different screen sizes
    - _Requirements: 6.1, 6.2_
  
  - [ ] 11.3 Implement responsive breakpoints
    - Mobile styles (320px - 767px)
    - Tablet styles (768px - 1023px)
    - Desktop styles (1024px+)
    - Test on actual devices
    - _Requirements: 6.3_
  
  - [ ] 11.4 Optimize touch targets for mobile
    - Ensure buttons are at least 44x44px
    - Increase spacing between interactive elements
    - Test on touch devices
    - _Requirements: 6.5_
  
  - [ ] 11.5 Implement responsive grid system
    - Use CSS Grid with auto-fit
    - Adjust columns based on viewport (1 col mobile, 2 col tablet, 3-4 col desktop)
    - Apply to card grids throughout app
    - _Requirements: 6.4_
  
  - [ ] 11.6 Test cross-browser compatibility
    - Test on Chrome, Firefox, Safari, Edge
    - Fix any browser-specific issues
    - Verify consistent rendering
    - _Requirements: 6.6_

- [ ] 12. Backend unit tests
  - [ ] 12.1 Write unit tests for syllabus content management
    - Test PATCH /api/syllabi/{id} endpoint
    - Test POST /api/syllabi/{id}/ai-chat endpoint
    - Test content validation and sanitization
    - Test authorization checks
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_
  
  - [ ] 12.2 Write unit tests for avatar upload
    - Test POST /api/users/avatar endpoint
    - Test file format validation
    - Test file size validation
    - Test image resize functionality
    - Test DELETE /api/users/avatar endpoint
    - _Requirements: 3.1, 3.2, 3.3, 3.4_
  
  - [ ] 12.3 Write unit tests for AI task management
    - Test GET /api/ai-tasks endpoint with pagination
    - Test GET /api/ai-tasks/{id} endpoint
    - Test DELETE /api/ai-tasks/{id} endpoint
    - Test task filtering and sorting
    - _Requirements: 2.2, 2.3, 2.4, 2.7_
  
  - [ ] 12.4 Write unit tests for quiz management
    - Test POST /api/quizzes/from-exercises endpoint
    - Test POST /api/quizzes/import endpoint
    - Test PATCH /api/quizzes/{id} endpoint
    - Test DELETE /api/quizzes/{id} endpoint
    - Test POST /api/quizzes/{id}/publish endpoint
    - Test POST /api/quizzes/{id}/unpublish endpoint
    - Test status transition validations
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9_

- [ ] 13. Frontend component tests
  - [ ] 13.1 Write tests for AvatarUpload component
    - Test file selection
    - Test drag-and-drop
    - Test file validation
    - Test upload progress
    - Test error handling
    - _Requirements: 3.1, 3.2_
  
  - [ ] 13.2 Write tests for AITaskManager component
    - Test task list rendering
    - Test status filtering
    - Test pagination
    - Test real-time updates
    - Test action buttons
    - _Requirements: 2.1, 2.3, 2.4, 2.7_
  
  - [ ] 13.3 Write tests for ExerciseSelector component
    - Test exercise list rendering
    - Test multi-select functionality
    - Test filtering
    - Test preview
    - _Requirements: 4.2_
  
  - [ ] 13.4 Write tests for QuizEditor component
    - Test drag-and-drop reordering
    - Test add/remove exercises
    - Test metadata editing
    - Test save functionality
    - _Requirements: 4.6_

- [ ] 14. Integration and end-to-end testing
  - [ ] 14.1 Test complete syllabus editing workflow
    - Upload syllabus → View content → Edit → Save → AI chat
    - Verify content persistence
    - Test error handling
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_
  
  - [ ] 14.2 Test AI task management workflow
    - Create multiple concurrent tasks
    - Monitor progress in task manager
    - Navigate to results
    - Delete completed tasks
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7_
  
  - [ ] 14.3 Test avatar upload workflow
    - Upload different image formats
    - Test file size validation
    - Verify image quality after resize
    - Test avatar display in navigation
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6_
  
  - [ ] 14.4 Test complete quiz management workflow
    - Create quiz from exercises
    - Import exercises from file
    - Edit quiz
    - Publish quiz
    - Take published quiz
    - Unpublish and edit
    - Delete draft quiz
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8, 4.9_
  
  - [ ] 14.5 Test responsive layout on multiple devices
    - Test on mobile phones (iOS, Android)
    - Test on tablets
    - Test on desktop browsers
    - Verify fixed navigation works correctly
    - Verify no content overlap or layout issues
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8_
