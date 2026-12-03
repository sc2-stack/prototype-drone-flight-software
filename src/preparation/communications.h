#pragma once

/**
 * @brief Interface for anything that can report a communications link status.
 *
 * Implemented by RadioCommunicationsLink in production and by
 * MockCommunicationsLink in tests.
 */
class CommunicationsLink
{
public:
    virtual ~CommunicationsLink() = default;

    /**
     * @brief Reports whether the communications link is up.
     * @return true if linked, false otherwise.
     */
    virtual bool isLinked() = 0;
};

/**
 * @brief Production CommunicationsLink backed by a configured linked flag.
 */
class RadioCommunicationsLink : public CommunicationsLink
{
public:
    /**
     * @brief Constructs a RadioCommunicationsLink with a fixed status.
     * @param linked Status this link will report from isLinked().
     */
    explicit RadioCommunicationsLink(bool linked);

    bool isLinked() override;

private:
    bool linked;
};

/**
 * @brief Runs the communications check as part of pre-flight/pre-deployment review.
 *
 * Prints a status line, then queries link for the real answer.
 *
 * @param link Communications link to query (real or test double).
 * @return Result of link.isLinked().
 */
bool checkCommunicationsLink(CommunicationsLink& link);
