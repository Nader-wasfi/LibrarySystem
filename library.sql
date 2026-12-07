
USE LibraryDB;
GO

-- جدول التصنيفات
CREATE TABLE Categories (
    CategoryID INT IDENTITY(1,1) PRIMARY KEY,
    CategoryName NVARCHAR(50) NOT NULL,
    Description NVARCHAR(200)
);
GO

CREATE INDEX CategoryName
ON Categories(CategoryName);
GO

-- جدول الكتب
CREATE TABLE Books (
    BookID INT IDENTITY(1,1) PRIMARY KEY,
    Title NVARCHAR(100) NOT NULL,
    Author NVARCHAR(60) NOT NULL,
    PublishYear INT,
    ISBN NVARCHAR(13),
    Copies INT NOT NULL,
    CategoryID INT NOT NULL,

    CONSTRAINT FK_Books_Categories
    FOREIGN KEY (CategoryID)
    REFERENCES Categories(CategoryID),

    CONSTRAINT CK_Copies
    CHECK (Copies >= 0)
);
GO

CREATE INDEX Title ON Books(Title);
GO

-- جدول الأعضاء
CREATE TABLE Members (
    MemberID INT IDENTITY(1,1) PRIMARY KEY,
    MemberName NVARCHAR(60) NOT NULL,
    Phone NVARCHAR(15),
    Email NVARCHAR(60),
    BirthDate DATETIME,
    JoinDate DATETIME NOT NULL,

    CONSTRAINT CK_Member_BirthDate
    CHECK (BirthDate < GETDATE())
);
GO

CREATE INDEX MemberName
ON Members(MemberName);
GO

-- جدول بطاقات العضوية
CREATE TABLE MembershipCards (
    CardID INT IDENTITY(1,1) PRIMARY KEY,
    MemberID INT NOT NULL,
    IssueDate DATETIME NOT NULL,
    ExpiryDate DATETIME NOT NULL,

    CONSTRAINT UQ_Cards_Member
    UNIQUE (MemberID),

    CONSTRAINT FK_Cards_Members
    FOREIGN KEY (MemberID)
    REFERENCES Members(MemberID),

    CONSTRAINT CK_Card_Dates
    CHECK (ExpiryDate > IssueDate)
);
GO

-- جدول أمناء المكتبة
CREATE TABLE Librarians (
    LibrarianID INT IDENTITY(1,1) PRIMARY KEY,
    LibrarianName NVARCHAR(60) NOT NULL,
    Phone NVARCHAR(15),
    HireDate DATETIME
);
GO

-- جدول الإعارات
CREATE TABLE Borrowing (
    BorrowID INT IDENTITY(1,1) PRIMARY KEY,
    MemberID INT NOT NULL,
    BookID INT NOT NULL,
    LibrarianID INT NOT NULL,
    BorrowDate DATETIME NOT NULL,
    DueDate DATETIME NOT NULL,
    ReturnDate DATETIME,

    CONSTRAINT FK_Borrowing_Members
    FOREIGN KEY (MemberID)
    REFERENCES Members(MemberID),

    CONSTRAINT FK_Borrowing_Books
    FOREIGN KEY (BookID)
    REFERENCES Books(BookID),

    CONSTRAINT FK_Borrowing_Librarians
    FOREIGN KEY (LibrarianID)
    REFERENCES Librarians(LibrarianID),

    CONSTRAINT CK_Borrow_Dates
    CHECK (DueDate > BorrowDate)
);
GO

CREATE INDEX BorrowDate
ON Borrowing(BorrowDate);
GO
