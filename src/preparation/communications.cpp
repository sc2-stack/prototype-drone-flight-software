#include "communications.h"
#include <iostream>

RadioCommunicationsLink::RadioCommunicationsLink(bool linked) : linked(linked)
{
}

bool RadioCommunicationsLink::isLinked()
{
    return linked;
}

bool checkCommunicationsLink(CommunicationsLink& link)
{
    std::cout << "Checking communications...\n";
    return link.isLinked();
}
