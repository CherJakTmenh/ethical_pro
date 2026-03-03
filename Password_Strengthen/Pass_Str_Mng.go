package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
	"regexp"
	"strings"
	"time"

	"golang.org/x/crypto/bcrypt"
)

type Entry struct {
	Username string `json:"username"`
	Hash     string `json:"hash"`
	Strength string `json:"strength"`
	Date     string `json:"date"`
	Length   int    `json:"length"`
}

func checkStrength(pwd string) (bool, string, int) {
	lengthOK := len(pwd) >= 8
	upperOK := regexp.MustCompile(`[A-Z]`).MatchString(pwd)
	lowerOK := regexp.MustCompile(`[a-z]`).MatchString(pwd)
	numberOK := regexp.MustCompile(`\d`).MatchString(pwd)
	specialOK := regexp.MustCompile(`[!@#$%^&*()_+\-=\[\]{}|;:,.<>?/~]`).MatchString(pwd)

	score := 0
	if lengthOK {
		score++
	}
	if upperOK {
		score++
	}
	if lowerOK {
		score++
	}
	if numberOK {
		score++
	}
	if specialOK {
		score++
	}

	if score <= 2 {
		return false, "WEAK", score
	}
	if score <= 3 {
		return false, "MEDIUM", score
	}
	return true, "STRONG", score
}

func logWeak(pwd string) {
	os.MkdirAll("data", 0755)
	f, _ := os.OpenFile("data/weak_log.txt", os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0644)
	f.WriteString(fmt.Sprintf("%s: %s\n", time.Now().Format(time.RFC3339), pwd))
	f.Close()
}

func storeEntry(username, pwd string) error {
	os.MkdirAll("data", 0755)
	hash, _ := bcrypt.GenerateFromPassword([]byte(pwd), bcrypt.DefaultCost)

	entry := Entry{
		Username: username,
		Hash:     string(hash),
		Strength: "Strong",
		Date:     time.Now().Format("2006-01-02"),
		Length:   len(pwd),
	}

	f, _ := os.OpenFile("data/vault.jsonl", os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0600)
	data, _ := json.Marshal(entry)
	f.WriteString(string(data) + "\n")
	f.Close()
	return nil
}

func main() {
	fmt.Println("🔐 Go Password Server READY (Roth Monyreach)")

	scanner := bufio.NewScanner(os.Stdin)
	for scanner.Scan() {
		line := scanner.Text()
		parts := strings.Fields(line)
		if len(parts) < 2 {
			continue
		}

		password := parts[0]
		username := parts[1]

		isStrong, strength, score := checkStrength(password)
		result := fmt.Sprintf("%s|%d|%t", strength, score, isStrong)

		if !isStrong {
			go logWeak(password)
		} else {
			storeEntry(username, password)
			result += "|STORED"
		}

		fmt.Println(result)
	}
}
