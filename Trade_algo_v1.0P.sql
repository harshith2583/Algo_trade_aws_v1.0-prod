-- MySQL dump 10.13  Distrib 8.0.38, for Win64 (x86_64)
--
-- Host: ec2-13-203-192-195.ap-south-1.compute.amazonaws.com    Database: Silver_db
-- ------------------------------------------------------
-- Server version	8.0.41

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `all_transactions`
--

DROP TABLE IF EXISTS `all_transactions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `all_transactions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `buy_price` decimal(10,2) NOT NULL,
  `sell_price` decimal(10,2) DEFAULT NULL,
  `buy_time` datetime NOT NULL,
  `sell_time` datetime DEFAULT NULL,
  `profit_loss` decimal(10,2) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `buy_order_id` varchar(50) DEFAULT NULL,
  `sell_order_id` varchar(50) DEFAULT NULL,
  `sellable_price` decimal(10,2) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=185 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `all_transactions_demo`
--

DROP TABLE IF EXISTS `all_transactions_demo`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `all_transactions_demo` (
  `id` int NOT NULL AUTO_INCREMENT,
  `buy_price` decimal(10,2) NOT NULL,
  `sell_price` decimal(10,2) DEFAULT NULL,
  `buy_time` datetime NOT NULL,
  `sell_time` datetime DEFAULT NULL,
  `profit_loss` decimal(10,2) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `buy_order_id` varchar(50) DEFAULT NULL,
  `sell_order_id` varchar(50) DEFAULT NULL,
  `sellable_price` decimal(10,2) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `buy_prices`
--

DROP TABLE IF EXISTS `buy_prices`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `buy_prices` (
  `buy_price` decimal(10,2) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `buy_transactions`
--

DROP TABLE IF EXISTS `buy_transactions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `buy_transactions` (
  `buy_id` int NOT NULL AUTO_INCREMENT,
  `buy_price` decimal(10,2) NOT NULL,
  `buy_time` datetime NOT NULL,
  `status` enum('open','closed') DEFAULT 'open',
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `sellable_price` decimal(10,2) DEFAULT NULL,
  `expected_profit_loss` decimal(10,2) DEFAULT NULL,
  `buy_order_id` varchar(50) DEFAULT NULL,
  PRIMARY KEY (`buy_id`),
  KEY `idx_buy_time` (`buy_time`),
  KEY `idx_status` (`status`)
) ENGINE=InnoDB AUTO_INCREMENT=820 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `sell_transactions`
--

DROP TABLE IF EXISTS `sell_transactions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `sell_transactions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `buy_id` int DEFAULT NULL,
  `sell_price` decimal(10,2) NOT NULL,
  `sell_time` datetime NOT NULL,
  `profit_loss` decimal(10,2) DEFAULT NULL,
  `created_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_sell_time` (`sell_time`),
  KEY `sell_transactions_ibfk_1` (`buy_id`),
  CONSTRAINT `sell_transactions_ibfk_1` FOREIGN KEY (`buy_id`) REFERENCES `buy_transactions` (`buy_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `trading_symbol`
--

DROP TABLE IF EXISTS `trading_symbol`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `trading_symbol` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `exchange` varchar(50) NOT NULL,
  `symbol_name` varchar(100) NOT NULL,
  `instrument_code` varchar(50) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `id` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `user_settings`
--

DROP TABLE IF EXISTS `user_settings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user_settings` (
  `drop_percentage` decimal(10,4) NOT NULL,
  `profit_percentage` decimal(10,4) NOT NULL,
  `first_buy_percentage` decimal(10,4) NOT NULL,
  `max_purchases` int NOT NULL,
  `timestamp` datetime DEFAULT CURRENT_TIMESTAMP,
  `id` int NOT NULL AUTO_INCREMENT,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=487 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Temporary view structure for view `weekly_profit_loss`
--

DROP TABLE IF EXISTS `weekly_profit_loss`;
/*!50001 DROP VIEW IF EXISTS `weekly_profit_loss`*/;
SET @saved_cs_client     = @@character_set_client;
/*!50503 SET character_set_client = utf8mb4 */;
/*!50001 CREATE VIEW `weekly_profit_loss` AS SELECT 
 1 AS `yearweek`,
 1 AS `total_profit_loss`*/;
SET character_set_client = @saved_cs_client;

--
-- Final view structure for view `weekly_profit_loss`
--

/*!50001 DROP VIEW IF EXISTS `weekly_profit_loss`*/;
/*!50001 SET @saved_cs_client          = @@character_set_client */;
/*!50001 SET @saved_cs_results         = @@character_set_results */;
/*!50001 SET @saved_col_connection     = @@collation_connection */;
/*!50001 SET character_set_client      = utf8mb4 */;
/*!50001 SET character_set_results     = utf8mb4 */;
/*!50001 SET collation_connection      = utf8mb4_0900_ai_ci */;
/*!50001 CREATE ALGORITHM=UNDEFINED */
/*!50013 DEFINER=`Vader`@`%` SQL SECURITY DEFINER */
/*!50001 VIEW `weekly_profit_loss` AS select yearweek(`all_transactions`.`sell_time`,3) AS `yearweek`,sum(`all_transactions`.`profit_loss`) AS `total_profit_loss` from `all_transactions` where (`all_transactions`.`sell_time` is not null) group by yearweek(`all_transactions`.`sell_time`,3) order by `yearweek` */;
/*!50001 SET character_set_client      = @saved_cs_client */;
/*!50001 SET character_set_results     = @saved_cs_results */;
/*!50001 SET collation_connection      = @saved_col_connection */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2025-10-08 17:23:56
