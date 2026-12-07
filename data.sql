
USE LibraryDB;
GO

-- 1. إضافة التصنيفات
INSERT INTO Categories (CategoryName, Description)
VALUES
(N'علوم الحاسب', N'كتب البرمجة وقواعد البيانات'),
(N'الأدب', N'روايات ودواوين شعر'),
(N'التاريخ', N'كتب التاريخ والحضارات');
GO

-- 2. إضافة الكتب
INSERT INTO Books
(Title, Author, PublishYear, ISBN, Copies, CategoryID)
VALUES
(N'قواعد البيانات', N'أ.د. زياد خليل', 2015, '9780000000011', 5, 1),
(N'ثرثرة فوق النيل', N'نجيب محفوظ', 1966, '9780000000028', 3, 2),
(N'تاريخ مصر القديمة', N'أحمد فخري', 2010, '9780000000035', 2, 3);
GO

-- 3. إضافة أعضاء المكتبة
INSERT INTO Members
(MemberName, Phone, Email, BirthDate, JoinDate)
VALUES
(N'أحمد سامي', '01010101010', 'ahmed@mail.com', '20020505', '20260901'),
(N'منى خالد', '01210101010', 'mona@mail.com', '20030606', '20260915'),
(N'كريم عادل', '01510101010', 'karim@mail.com', '20010707', '20261020');
GO

-- 4. إضافة بطاقات العضوية
INSERT INTO MembershipCards
(MemberID, IssueDate, ExpiryDate)
VALUES
(1, '20260901', '20270901'),
(2, '20260915', '20270915'),
(3, '20261020', '20271020');
GO

-- 5. إضافة أمناء المكتبة
INSERT INTO Librarians
(LibrarianName, Phone, HireDate)
VALUES
(N'محمود حسن', '01110000001', '20200101'),
(N'سارة إبراهيم', '01110000002', '20220310'),
(N'هبة مصطفى', '01110000003', '20240705');
GO

-- 6. إضافة عمليات الإعارة
INSERT INTO Borrowing
(MemberID, BookID, LibrarianID, BorrowDate, DueDate, ReturnDate)
VALUES
(1, 1, 1, '20261102', '20261116', '20261114'),
(2, 2, 2, '20261105', '20261119', '20261120'),
(3, 1, 3, '20261110', '20261124', NULL);
GO

