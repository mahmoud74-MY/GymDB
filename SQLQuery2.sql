/* =====================================================
   Gym Membership System - Database Setup
   شغّله كله مرة واحدة (F5). ممكن تشغّله تاني في أي وقت:
   بيمسح الداتابيز ويعملها من الأول.
   ===================================================== */

/* ---------- 0) إنشاء الداتابيز ---------- */
USE master;
GO
IF DB_ID('GymDB') IS NOT NULL
BEGIN
    ALTER DATABASE GymDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE GymDB;
END
GO
CREATE DATABASE GymDB;
GO
USE GymDB;
GO

/* =====================================================
   1) جدول الأعضاء  Members
   ===================================================== */
CREATE TABLE Members (
    Member_ID INT           NOT NULL PRIMARY KEY,   -- بيتولد تلقائي من الـ Trigger تحت (1,2,3...)
    Name      NVARCHAR(100) NOT NULL,
    Phone     VARCHAR(20)   NOT NULL UNIQUE,
    Address   NVARCHAR(200) NULL
);
GO

/* Trigger: بيدّي كل عضو جديد رقم = آخر رقم + 1 (من غير فجوات) */
CREATE TRIGGER trg_Members_AutoID ON Members
INSTEAD OF INSERT
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @max INT = ISNULL((SELECT MAX(Member_ID) FROM Members WITH (UPDLOCK, HOLDLOCK)), 0);
    INSERT INTO Members (Member_ID, Name, Phone, Address)
    SELECT @max + ROW_NUMBER() OVER (ORDER BY (SELECT NULL)), Name, Phone, Address
    FROM inserted;
END
GO

/* =====================================================
   2) جدول الاشتراكات  Memberships
   ===================================================== */
CREATE TABLE Memberships (
    Membership_ID   INT         NOT NULL PRIMARY KEY,   -- تلقائي من الـ Trigger
    Member_ID       INT         NOT NULL
        REFERENCES Members(Member_ID) ON DELETE CASCADE,
    Membership_Type VARCHAR(20) NOT NULL
        CHECK (Membership_Type IN ('Monthly','Quarterly','Half-Yearly','Yearly')),
    Start_Date      DATE        NOT NULL,
    End_Date        DATE        NOT NULL,
    Price           DECIMAL(10,2) NOT NULL CHECK (Price > 0),
    CHECK (End_Date >= Start_Date)
);
GO

CREATE TRIGGER trg_Memberships_AutoID ON Memberships
INSTEAD OF INSERT
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @max INT = ISNULL((SELECT MAX(Membership_ID) FROM Memberships WITH (UPDLOCK, HOLDLOCK)), 0);
    INSERT INTO Memberships (Membership_ID, Member_ID, Membership_Type, Start_Date, End_Date, Price)
    SELECT @max + ROW_NUMBER() OVER (ORDER BY (SELECT NULL)),
           Member_ID, Membership_Type, Start_Date, End_Date, Price
    FROM inserted;
END
GO

/* =====================================================
   3) جدول المدفوعات  Payments
   ===================================================== */
CREATE TABLE Payments (
    Payment_ID     INT         NOT NULL PRIMARY KEY,    -- تلقائي من الـ Trigger
    Membership_ID  INT         NOT NULL
        REFERENCES Memberships(Membership_ID) ON DELETE CASCADE,
    Payment_Date   DATE        NOT NULL,
    Amount         DECIMAL(10,2) NOT NULL CHECK (Amount > 0),
    Payment_Method VARCHAR(20) NOT NULL
        CHECK (Payment_Method IN ('Cash','Card','Bank Transfer','Mobile Wallet'))
);
GO

CREATE TRIGGER trg_Payments_AutoID ON Payments
INSTEAD OF INSERT
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @max INT = ISNULL((SELECT MAX(Payment_ID) FROM Payments WITH (UPDLOCK, HOLDLOCK)), 0);
    INSERT INTO Payments (Payment_ID, Membership_ID, Payment_Date, Amount, Payment_Method)
    SELECT @max + ROW_NUMBER() OVER (ORDER BY (SELECT NULL)),
           Membership_ID, Payment_Date, Amount, Payment_Method
    FROM inserted;
END
GO

/* =====================================================
   4) بيانات تجريبية: Members
   ===================================================== */
INSERT INTO Members (Name, Phone, Address) VALUES
('Ahmed Ali',    '01012345678', 'Cairo'),
('Sara Mohamed', '01123456789', 'Giza'),
('Omar Hassan',  '01234567890', 'Alexandria');
GO

/* =====================================================
   5) بيانات تجريبية: Memberships
   ===================================================== */
DECLARE @today DATE = CAST(GETDATE() AS DATE);

INSERT INTO Memberships (Member_ID, Membership_Type, Start_Date, End_Date, Price) VALUES
(1, 'Monthly',   DATEADD(DAY,-10,@today), DATEADD(DAY, 20,@today),  500),
(2, 'Quarterly', DATEADD(DAY,-30,@today), DATEADD(DAY, 60,@today), 1300),
(3, 'Monthly',   DATEADD(DAY,-60,@today), DATEADD(DAY,-30,@today),  500);

/* =====================================================
   6) بيانات تجريبية: Payments
   ===================================================== */
INSERT INTO Payments (Membership_ID, Payment_Date, Amount, Payment_Method) VALUES
(1, DATEADD(DAY,-10,@today), 500, 'Cash'),
(2, DATEADD(DAY,-30,@today), 800, 'Card'),
(3, DATEADD(DAY,-60,@today), 500, 'Mobile Wallet');
GO

/* =====================================================
   7) عرض الجداول للتأكد
   ===================================================== */
SELECT * FROM Members;
SELECT * FROM Memberships;
SELECT * FROM Payments;